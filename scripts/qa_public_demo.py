import argparse
import http.cookiejar
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path


def read_response(response):
    return response.read().decode("utf-8", "replace")


def extract_csrf(html):
    match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    if not match:
        raise RuntimeError("CSRF token nao encontrado.")
    return match.group(1)


def first_select_value(html, field_name):
    match = re.search(
        rf'<select[^>]+name="{re.escape(field_name)}"[\s\S]*?</select>',
        html,
    )
    if not match:
        return None
    values = re.findall(r'<option value="([^"]*)"', match.group(0))
    return next((value for value in values if value), None)


def build_multipart(fields, file_field, file_path):
    boundary = "----AtestoAeroQA" + uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode()
        )

    file_bytes = file_path.read_bytes()
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
            "Content-Type: text/csv\r\n\r\n"
        ).encode()
        + file_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return boundary, b"".join(parts)


class QaClient:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.cookiejar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookiejar),
            urllib.request.HTTPRedirectHandler(),
        )

    def get(self, path):
        with self.opener.open(self.base_url + path, timeout=30) as response:
            return response.status, response.geturl(), read_response(response)

    def post_form(self, path, data):
        body = urllib.parse.urlencode(data).encode()
        request = urllib.request.Request(
            self.base_url + path,
            data=body,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin": self.base_url,
                "Referer": self.base_url + path,
            },
            method="POST",
        )
        with self.opener.open(request, timeout=30) as response:
            return response.status, response.geturl(), read_response(response)

    def post_multipart(self, path, fields, file_field, file_path):
        boundary, body = build_multipart(fields, file_field, file_path)
        request = urllib.request.Request(
            self.base_url + path,
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Content-Length": str(len(body)),
                "Origin": self.base_url,
                "Referer": self.base_url + path,
            },
            method="POST",
        )
        with self.opener.open(request, timeout=60) as response:
            return response.status, response.geturl(), read_response(response)


def main():
    parser = argparse.ArgumentParser(description="QA HTTP basico da demo publica Atesto Aero.")
    parser.add_argument("--base-url", default="https://atestoaero.tech")
    parser.add_argument("--username", default="demo@atestoaero.com.br")
    parser.add_argument("--password", default="Atesto@2026")
    parser.add_argument("--upload", action="store_true", help="Cria um voo QA usando sample_telemetry.csv.")
    args = parser.parse_args()

    client = QaClient(args.base_url)
    checks = []

    for path in ["/", "/login/", "/consulta/"]:
        status, url, html = client.get(path)
        checks.append((path, status == 200, f"HTTP {status} - {url}"))

    status, _, login_html = client.get("/login/")
    csrf = extract_csrf(login_html)
    status, url, html = client.post_form(
        "/login/",
        {
            "csrfmiddlewaretoken": csrf,
            "username": args.username,
            "password": args.password,
        },
    )
    logged_in = status == 200 and "Entrar no AtestoAero" not in html
    checks.append(("login demo", logged_in, f"HTTP {status} - {url}"))

    for path in ["/", "/documents/", "/upload/", "/consulta/"]:
        status, url, html = client.get(path)
        needs_login = "Entrar no AtestoAero" in html
        checks.append((path, status == 200 and not needs_login, f"HTTP {status} - login_form={needs_login}"))

    flight_id = None
    if args.upload:
        status, _, upload_html = client.get("/upload/")
        csrf = extract_csrf(upload_html)
        drone_id = first_select_value(upload_html, "drone")
        label_id = first_select_value(upload_html, "pesticide_label")
        sample = Path("sample_telemetry.csv")
        if not drone_id or not label_id:
            checks.append(("upload choices", False, f"drone={drone_id}; label={label_id}"))
        elif not sample.exists():
            checks.append(("sample_telemetry.csv", False, "arquivo nao encontrado"))
        else:
            fields = {
                "csrfmiddlewaretoken": csrf,
                "drone": drone_id,
                "pesticide_label": label_id,
                "operator_name": "QA Demo Publica",
                "farm_name": "Fazenda QA",
                "field_name": "Talhao QA",
                "crop": "soja",
                "treated_area_ha": "12.5",
                "activity_type": "pesticide",
                "application_type": "foliar",
                "product_class": "fungicide",
                "applied_volume_l": "18",
                "applied_dose": "1.5",
                "dose_unit": "L/ha",
                "flight_height_m": "7",
                "wind_speed_kmh": "8",
                "wind_direction_deg": "90",
                "temperature_c": "27",
                "relative_humidity_pct": "62",
                "water_body_distance_m": "300",
                "nozzle_model": "XR 110015 / leque plano",
            }
            status, url, html = client.post_multipart("/upload/", fields, "original_file", sample)
            match = re.search(r"/flights/([0-9a-f-]{36})/", url) or re.search(
                r"/flights/([0-9a-f-]{36})/",
                html,
            )
            flight_id = match.group(1) if match else None
            checks.append(("upload telemetria QA", status == 200 and bool(flight_id), f"HTTP {status} - {url}"))

            if flight_id:
                for path in [
                    f"/flights/{flight_id}/",
                    f"/flights/{flight_id}/dossier/",
                    f"/verify/{flight_id}/",
                    f"/flights/{flight_id}/dossier.pdf",
                ]:
                    status, url, html = client.get(path)
                    checks.append((path, status == 200, f"HTTP {status} - {url}"))
                    if path == f"/verify/{flight_id}/":
                        private_detail_link = f'href="/flights/{flight_id}/"' in html
                        public_map_anchor = 'href="#flight-map"' in html
                        checks.append(
                            (
                                "portal publico sem link privado de evidencia geografica",
                                not private_detail_link and public_map_anchor,
                                f"private_detail_link={private_detail_link}; public_map_anchor={public_map_anchor}",
                            )
                        )
                        anonymous = QaClient(args.base_url)
                        anonymous_status, anonymous_url, _ = anonymous.get(f"/flights/{flight_id}/")
                        checks.append(
                            (
                                "link operacional antigo redireciona para portal publico",
                                anonymous_status == 200 and f"/verify/{flight_id}/" in anonymous_url,
                                f"HTTP {anonymous_status} - {anonymous_url}",
                            )
                        )

    failed = False
    print("QA publico Atesto Aero")
    print(f"Base URL: {args.base_url}")
    for name, ok, detail in checks:
        marker = "OK" if ok else "FAIL"
        print(f"[{marker}] {name} - {detail}")
        failed = failed or not ok
    if flight_id:
        print(f"Voo QA criado: {flight_id}")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except urllib.error.HTTPError as exc:
        print(f"[FAIL] HTTPError {exc.code}: {exc.geturl()}")
        print(read_response(exc)[:1000])
        raise SystemExit(1)
    except Exception as exc:
        print(f"[FAIL] {type(exc).__name__}: {exc}")
        raise SystemExit(1)
