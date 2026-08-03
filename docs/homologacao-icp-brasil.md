# Homologacao ICP-Brasil/PAdES

Este guia prepara o AtestoAero para homologacao com Bry, Soluti ou outro provedor de assinatura digital qualificada.

## Objetivo

Validar que o PDF do atestado e enviado ao provedor, recebe assinatura PAdES ICP-Brasil, retorna assinado, tem hash recalculado e fica registrado na trilha de auditoria do AtestoAero.

## O que solicitar ao provedor

- Endpoint REST de homologacao e producao.
- Metodo de envio: `multipart/form-data` ou JSON com PDF em base64.
- Nome do campo do arquivo/PDF.
- Forma de autenticacao: Bearer token, `x-api-key`, certificado cliente ou outra.
- Se usar OAuth: token URL, `client_id`, `client_secret`, escopos, audience e metodo (`basic` ou `body`).
- Campos obrigatorios: perfil PAdES, certificado/alias, razao, localidade, politica de assinatura e identificador do assinante.
- Formato da resposta: PDF binario ou JSON com PDF assinado em base64.
- Campo de protocolo/transacao.
- Regras de carimbo de tempo e LTV, quando disponiveis.
- Evidencia de que o certificado usado e ICP-Brasil e que a assinatura e PAdES.

## Configuracao

Use `.env.icp.example` como base e ajuste o `.env`:

```env
SIGNATURE_PROVIDER=bry
SIGNATURE_AUTH_MODE=oauth_client_credentials
SIGNATURE_OAUTH_TOKEN_URL=https://cloud-hom.bry.com.br/token-service/jwt
SIGNATURE_OAUTH_CLIENT_ID=client-id
SIGNATURE_OAUTH_CLIENT_SECRET=client-secret
SIGNATURE_OAUTH_AUTH_METHOD=body
SIGNATURE_API_URL=https://hub2.hom.bry.com.br/fw/v1/pdf/kms/lote/assinaturas
SIGNATURE_API_REQUEST_MODE=multipart_json_file
SIGNATURE_API_JSON_ROOT_FIELD=dados_assinatura
SIGNATURE_API_FILE_FIELD=documento[0]
SIGNATURE_API_EXTRA_HEADERS={"kms_type":"BRYKMS"}
SIGNATURE_API_PAYLOAD_TEMPLATE={"dados_assinatura":{"kms_data":"{{kms_data}}","algoritmoHash":"SHA256","perfil":"{{profile}}","restructure":true}}
SIGNATURE_KMS_CERTIFICATE_UUID=uuid-do-certificado-no-painel-bry
SIGNATURE_KMS_CERTIFICATE_UUID_FIELD=uuid_certificado
SIGNATURE_PADES_PROFILE=ADRB
SIGNATURE_KMS_PIN_BASE64=pin-do-compartimento-em-base64
```

Se o provedor entregar token fixo em vez de OAuth:

```env
SIGNATURE_AUTH_MODE=bearer_token
SIGNATURE_API_TOKEN=token-de-homologacao
```

Para o token service da BRy, o endpoint validado em homologacao aceita `application/x-www-form-urlencoded` com:

```text
grant_type=client_credentials
client_id=...
client_secret=...
```

Para API BRy PDF/KMS conforme Swagger HubSigner:

```env
SIGNATURE_API_REQUEST_MODE=multipart_json_file
SIGNATURE_API_JSON_ROOT_FIELD=dados_assinatura
SIGNATURE_API_FILE_FIELD=documento[0]
```

Nesse modo o AtestoAero envia `multipart/form-data`, com:

- `documento[0]`: PDF binario a ser assinado.
- `dados_assinatura`: JSON com `perfil`, `algoritmoHash` e `kms_data`.

Se a API exigir headers contratuais, configure:

```env
SIGNATURE_API_EXTRA_HEADERS={"kms_type":"BRYKMS"}
```

No contrato BRy KMS, o token OAuth da aplicacao apenas autoriza o uso da API. Para assinar de fato, a BRy tambem exige `kms_data` com `pin` ou `token` do certificado remoto.

Conforme orientacao da BRy:

- O PIN corresponde a senha de autorizacao do compartimento.
- Essa senha e criada no momento em que o certificado e adquirido ou importado para dentro do KMS.
- O PIN deve ser convertido para Base64 antes de ser enviado.
- Tambem e necessario informar o UUID do certificado no campo tecnico `uuid_certificado`.
- O UUID fica no painel BRy Cloud em `Certificado Digital > Gerenciar`.

Preenchimento recomendado:

```env
SIGNATURE_KMS_CERTIFICATE_UUID=uuid-do-certificado
SIGNATURE_KMS_CERTIFICATE_UUID_FIELD=uuid_certificado
SIGNATURE_KMS_PIN_BASE64=pin-em-base64
```

Se preferir, em ambiente local o AtestoAero tambem aceita o PIN cru e converte para Base64 em memoria:

```env
SIGNATURE_KMS_PIN=pin-cru-do-compartimento
```

Evite esta forma em producao; prefira gerenciador de segredos e credenciais ja codificadas. Esses valores nao sao o `client_secret` OAuth.

Valide a configuracao local sem assinar nem consumir envio:

```bash
docker compose exec app python manage.py validate_bry_kms_config
```

Se a BRy informar um JSON contratual exato, use `SIGNATURE_API_PAYLOAD_TEMPLATE`. Quando essa variavel esta preenchida, ela substitui a montagem padrao do JSON. Para BRy PDF/KMS, mantenha o template com `perfil`, `algoritmoHash` e `kms_data`:

```env
SIGNATURE_API_PAYLOAD_TEMPLATE={"dados_assinatura":{"kms_data":"{{kms_data}}","algoritmoHash":"SHA256","perfil":"{{profile}}","restructure":true}}
```

Placeholders disponiveis:

- `{{pdf_base64}}`
- `{{filename}}`
- `{{verification_id}}`
- `{{data_sha256}}`
- `{{signature_format}}`
- `{{profile}}`
- `{{provider}}`
- qualquer campo definido em `SIGNATURE_API_EXTRA_FIELDS`

Antes de chamar a BRy, confira o payload redigido:

```bash
docker compose exec app python manage.py preview_icp_payload
```

Para assinatura de PDF via BRy KMS, priorize:

```text
POST https://hub2.hom.bry.com.br/fw/v1/pdf/kms/lote/assinaturas
```

## Inventario BRy KMS

A especificacao BRy KMS Cloud informa que, alem do JWT da aplicacao, operacoes em HSM exigem credencial privada do compartimento. Na API KMS REST isso aparece nos headers:

- `kms_credencial`
- `kms_credencial_tipo`: `PIN`, `OTP` ou `TOKEN`

No endpoint PDF/KMS do Hub, essa mesma autorizacao aparece dentro de `dados_assinatura.kms_data` como `pin` ou `token`.

Para checar se a conta ja possui compartimento/chave/certificado KMS disponivel:

```bash
docker compose exec app python manage.py inspect_bry_kms
```

Se retornar `Compartimentos: 0` ou `Chaves/certificados: 0`, ainda falta criar/ativar o compartimento BRy KMS e importar/emitir o certificado que assinara os PDFs. Se a chave existir, mas `certificado publico` aparecer como `ausente`, finalize a emissao/importacao/vinculacao do certificado antes de testar a assinatura PAdES.

### Diagnostico BRy - chave sem certificado

Em 26/06/2026, o suporte da BRy confirmou o diagnostico:

> A chave havia sido gerada no KMS, porem ainda nao havia certificado emitido ou vinculado a ela.

Nesse caso, o inventario mostra:

```text
compartimento: HABILITADO
protocolo de emissao: ausente
certificado publico: ausente
```

E a tentativa de assinatura PDF/PAdES pode retornar:

```text
Chave publica do certificado esta vazia
```

A recomendacao da BRy para testes e usar o ambiente de homologacao:

```text
https://cloud-hom.bry.com.br
```

No ambiente de homologacao, solicite um certificado de testes sem custo. Com o certificado emitido e vinculado ao KMS, os campos `protocoloEmissao` e `certificado` devem aparecer no inventario e a assinatura via API deve funcionar.

Nao reutilize automaticamente UUID, PIN, `client_id` ou `client_secret` de producao no ambiente de homologacao. Homologacao e producao devem ter credenciais e certificado proprios.

Para a documentacao PSC ICP-Brasil da BRy, o servidor base muda para:

```env
SIGNATURE_KMS_API_BASE_URL=https://kms.bry.com.br/kms/rest/v1-psc
```

E as credenciais do compartimento aparecem com nomes especificos:

- `bry_kms_pin`: PIN em Base64
- `bry_kms_otp`: OTP em texto plano ou Base64
- `bry_kms_token`: token de pre-autorizacao em hexadecimal

No Hub PDF/KMS, quando `kms_type=PSC`, a API tambem pode exigir dados do PSC em `dados_assinatura.kms_data`, como `url` e credencial do provedor. Use a documentacao da BRy/PSC escolhido para montar esse objeto.

O endpoint CMS/KMS (`/fw/v1/cms/kms/assinaturas`) e voltado a assinatura CMS destacada/criptografica, nao ao PDF/PAdES final do atestado.

Depois reinicie:

```bash
docker compose up -d --force-recreate app worker
```

## Teste de token

Antes de enviar PDF para assinatura, valide apenas a autenticacao. Esse teste nao consome envio de assinatura:

```bash
docker compose exec app python manage.py test_icp_token
```

Saida esperada:

- `Resultado: OK - token de acesso obtido`
- token mascarado, exibindo apenas prefixo e sufixo
- sem impressao de `client_id`, `client_secret` ou bearer token completo

## Teste de assinatura

Execute:

```bash
docker compose exec app python manage.py test_icp_signature --strict
```

Saida esperada:

- `Resultado: OK`
- protocolo/transacao retornado pelo provedor
- hash SHA-256 do PDF assinado
- arquivo salvo em `output/pdf/homologacao-icp-brasil-assinado.pdf`
- marcadores PDF/PAdES como `ByteRange` ou `Sig`

### Resultado de homologacao em 07/07/2026

O endpoint de homologacao que aceitou o token emitido por `cloud-hom` foi:

```text
https://hub2.hom.bry.com.br/fw/v1/pdf/kms/lote/assinaturas
```

Com token OAuth valido, `kms_type=BRYKMS`, `perfil=ADRB`, `algoritmoHash=SHA256`, `restructure=true`, campo `documento[0]` e `kms_data.uuid_certificado`, a BRy respondeu:

```text
400 - Chave publica do certificado esta vazia
chave: excecao.hub.kms
traceId: f41cbc92b3e3c2c3
```

Esse retorno indica que a chamada chegou ao Hub/KMS da BRy, mas o UUID configurado ainda nao possui certificado publico emitido, importado ou vinculado corretamente. O proximo passo nao e alterar payload; e concluir a emissao/importacao do certificado de homologacao no KMS ou confirmar com a BRy qual UUID de certificado deve ser usado.

Em 10/07/2026, o teste foi repetido com o UUID do `Certificado 3` informado no painel BRy Cloud. A autenticacao OAuth continuou OK, o payload foi aceito, mas a BRy retornou novamente:

```text
400 - Chave publica do certificado esta vazia
chave: excecao.hub.kms
traceId: b9afe190827b6fa5
```

Esse resultado reforca que o bloqueio esta no estado do certificado em homologacao, nao no endpoint, token ou formato da requisicao.

## Teste no fluxo real do AtestoAero

1. Cadastre documentos do operador.
2. Envie um log de voo.
3. Aguarde o processamento assíncrono.
4. Abra o atestado no portal publico.
5. Confira:
   - provedor diferente de `stub-icp-brasil`
   - protocolo de assinatura preenchido
   - hash do PDF assinado preenchido
   - integridade válida
   - dossiê PDF exibindo assinatura real

## Critério de aceite

- O provedor retorna PDF diferente do original.
- O PDF retornado inicia com `%PDF`.
- O PDF contem marcadores basicos de assinatura (`/ByteRange` ou `/Sig`).
- O AtestoAero registra protocolo, provedor, status, hash final e metadados.
- O portal publico valida os hashes.
- O Dossiê Regulatório do Voo e o pacote regulatorio JSON exibem a assinatura real.

## Observacao

O modo `stub-icp-brasil` serve apenas para demonstracao. Para uso juridico em producao, a assinatura deve ser homologada com credenciais reais, certificado ICP-Brasil, politica PAdES exigida pelo provedor e validacao formal do arquivo assinado.

