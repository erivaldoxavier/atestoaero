# Perguntas frequentes institucionais

## O AtestoAero substitui o MAPA, a ANAC ou outro regulador?

Nao. O AtestoAero nao substitui orgaos reguladores. Ele organiza evidencias digitais para apoiar operadores, produtores, entidades e fiscalizacoes.

## O atestado ja tem validade juridica plena?

O MVP ja possui cadeia de hash, PDF, QR Code, portal publico e auditoria. A validade juridica plena depende da conclusao da assinatura PAdES/ICP-Brasil real e da validacao do uso em contexto contratual/regulatorio.

## A assinatura ICP-Brasil ja esta funcionando?

A integracao tecnica com a BRy esta preparada e a autenticacao OAuth esta funcionando. O ponto pendente e a vinculacao do certificado publico no KMS da BRy para concluir a assinatura PAdES real.

## Quais dados o sistema registra?

Registra dados da operacao, operador, drone, produto, dose, cultura, area, tipo de aplicacao, altura de voo, meteorologia, coordenadas, telemetria, documentos, hashes, PDF e auditoria.

## Como o QR Code funciona?

O QR Code aponta para o portal publico do atestado. Qualquer pessoa com o link pode consultar a integridade e os dados principais do documento, sem login.

## Por que o QR Code local nao abre no celular?

Quando o sistema roda em `localhost`, o celular nao consegue acessar o computador. Para funcionar em reuniao, e necessario usar URL publica, como `https://demo.atestoaero.com.br`.

## O sistema depende de API oficial da DJI?

Nao para o MVP. O MVP aceita arquivos exportaveis em CSV/TXT/KML. A arquitetura esta preparada para evoluir para DJI SmartFarm/API ou parceiro autorizado no futuro.

## O sistema le arquivos DAT binarios da DJI?

O MVP identifica `.DAT`, mas exige um decoder homologado configurado para converter o arquivo para CSV/TXT. O caminho preferencial e usar exportacoes estruturadas, evitando engenharia reversa.

## De onde virao as bulas oficiais?

A fonte principal recomendada e o AGROFIT/MAPA. Anvisa, Ibama, Agrodefesa-GO e bulas de fabricantes devem ser usadas como fontes complementares e registradas com URL, data e hash.

## O que significa semaforo verde, amarelo e vermelho?

Verde indica operacao compativel com as regras cadastradas. Amarelo indica atencao ou ressalva tecnica. Vermelho indica descumprimento critico de regra cadastrada.

## O operador precisa de login?

Sim. Dashboard, upload, documentos e gestao exigem login. O portal publico de verificacao nao exige login.

## O governo precisa de login?

Nao para consultar um atestado especifico pelo QR Code. Para acessos institucionais mais amplos, pode ser criado perfil proprio no futuro.

## O que diferencia o AtestoAero de um dashboard de telemetria?

O foco do AtestoAero e prova auditavel: PDF, QR Code, hashes, documentos, auditoria, fonte de regras e Dossie Regulatorio do Voo.

## O sistema valida ICA 100-40 automaticamente?

O MVP registra evidencias relacionadas a aeronave, operador, documentos, periodo, coordenadas e perfil operacional. A autorizacao de acesso ao espaco aereo, quando exigida, ainda deve ser validada manualmente ou por futura integracao com sistemas oficiais/operacionais do DECEA.

## Qual e o custo operacional esperado?

O MVP foi desenhado para rodar em VPS ou VM simples, com Docker, PostgreSQL, MinIO e Caddy, evitando Kubernetes, Redis pago e frontend desacoplado.

## O que falta para piloto real?

Falta concluir assinatura ICP-Brasil real, cadastrar defensivos prioritarios com fonte oficial, subir URL publica estavel e testar com operadores reais.

