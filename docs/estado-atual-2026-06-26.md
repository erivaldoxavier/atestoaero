# Estado atual - 26/06/2026

## Resumo

O AtestoAero esta com o MVP local funcional e a integracao BRy em fase de homologacao.

Hoje avancamos principalmente em:

- organizacao da documentacao institucional;
- confirmacao tecnica do ambiente BRy de homologacao;
- ajuste do `.env` para token e KMS de homologacao;
- diagnostico definitivo sobre a falta do certificado publico no KMS.

## SaaS

O MVP possui:

- Django com Docker;
- PostgreSQL;
- MinIO;
- dashboard;
- upload de telemetria;
- parser CSV/TXT/KML;
- evidencia geografica;
- campos de rastreabilidade da Portaria MAPA 298/2021;
- motor de conformidade;
- PDF de atestado;
- QR Code;
- portal publico;
- Dossie Regulatorio do Voo;
- auditoria encadeada por hash;
- documentos do operador;
- backup;
- adaptador ICP-Brasil/BRy.

## Documentacao institucional

Foi criada a pasta:

```text
docs/institucional/
```

Com:

- `README.md`
- `visao-executiva.md`
- `proposta-sindag.md`
- `roteiro-demonstracao.md`
- `seguranca-auditoria-regulatoria.md`
- `perguntas-frequentes.md`
- `checklist-reuniao.md`

Essa camada serve para apresentacao ao SINDAG, MAPA, ANAC, operadores, investidores e parceiros.

## BRy - status tecnico

Homologacao BRy:

- token OAuth: OK;
- KMS homologacao: OK;
- compartimento KMS: encontrado;
- UUID do certificado: encontrado;
- PIN/configuracao KMS: OK;
- chaves no KMS: encontradas;
- certificado publico: ainda ausente;
- protocolo de emissao: ainda ausente.

O suporte da BRy confirmou que o problema era:

```text
chave criada no KMS, mas sem certificado emitido ou vinculado.
```

Depois foi gerada uma requisicao de certificado:

```text
PKCS#10 / CSR
```

Isso significa que a chave privada esta no KMS, mas ainda falta emitir o certificado digital de teste a partir da CSR e importar o certificado emitido no Certificado em Nuvem.

## Ponto exato para amanha

Nao criar novas chaves.

Proximo passo:

1. Entrar no ambiente `https://cloud-hom.bry.com.br`.
2. Localizar onde enviar/usar a requisicao PKCS#10/CSR.
3. Emitir certificado de teste.
4. Importar o certificado emitido no Certificado em Nuvem.
5. Rodar:

```bash
docker compose exec app python manage.py inspect_bry_kms
```

Resultado esperado:

```text
protocolo de emissao: presente
certificado publico: presente
```

Depois disso, testar assinatura:

```bash
docker compose exec app python manage.py test_icp_signature --strict
```

## Atencao

Nao colar `client_secret`, PIN, senha ou certificados privados no chat.

A CSR/PKCS#10 nao e chave privada, mas contem dados de identificacao. Deve ser usada apenas no ambiente BRy ou com suporte/autorizadora adequada.

## Frase para suporte BRy, se necessario

```text
Foi gerada a requisicao PKCS#10/CSR no Certificado em Nuvem de homologacao.

Onde devo enviar/importar essa CSR no ambiente cloud-hom para emitir o certificado de testes gratuito?

Depois de emitido, onde faco a importacao do certificado no Certificado em Nuvem para concluir o vinculo com a chave KMS?
```

