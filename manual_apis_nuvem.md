# Identificação em nuvem (opcional)

O iBirder identifica a ave **no seu computador** com o modelo BioCLIP embarcado, cobrindo **11.168 espécies do mundo** (cerca de **1.759 com registro no Brasil**). Com **uma chave sua** configurada, o app confirma toda identificação em um serviço na nuvem. Sem chave, o resultado local aparece como sugestão para você conferir.

- **O que é enviado:** só uma cópia reduzida da foto (até 1024 pixels, sem metadados). A foto original nunca sai do computador.
- **É obrigatório?** Não. Sem chaves, o iBirder funciona normalmente; nas fotos difíceis, você pode usar a **Busca Manual (`Ctrl+K`)** ou o **Google Lens**.

## Qual serviço escolher?

| Critério | **iNaturalist** (recomendado) | **Google Cloud Vision** |
|---|---|---|
| Custo | Grátis | Cota gratuita até 1.000 consultas por mês |
| Precisa de cartão de crédito? | Não | Sim (o Google exige para ativar) |
| Qualidade para aves | Especialista em biodiversidade | Genérica (serve como reforço) |
| Validade da chave | Cerca de 24 horas (pode renovar) | Não expira |

---

## 1. Token do iNaturalist (2 minutos)

1. Entre na sua conta em [inaturalist.org](https://www.inaturalist.org).
2. Depois do login, abra [inaturalist.org/users/api_token](https://www.inaturalist.org/users/api_token).
3. Selecione todo o texto (`Ctrl+A`) e copie (`Ctrl+C`). O iBirder pega só o código automaticamente.
4. Em **Configurações > Integrações em nuvem**, cole em **Token iNaturalist**, clique em **Testar chaves** e salve.

> **Validade:** esse código dura cerca de 24 horas. Quando expirar, o teste informa "Token inválido ou expirado"; basta repetir os passos acima.

---

## 2. Chave do Google Cloud Vision (opcional)

1. Crie o projeto `iBirder` em [console.cloud.google.com/projectcreate](https://console.cloud.google.com/projectcreate).
2. Vincule uma conta de faturamento em [console.cloud.google.com/billing](https://console.cloud.google.com/billing). Vale criar um alerta de gastos baixo (por exemplo, R$ 5).
3. Ative a **Cloud Vision API** em [console.cloud.google.com/apis/library/vision.googleapis.com](https://console.cloud.google.com/apis/library/vision.googleapis.com).
4. Em **Credenciais**, crie uma **Chave de API** e restrinja o uso só à **Cloud Vision API**.
5. Cole a chave em **Configurações > Integrações em nuvem**, clique em **Testar chaves** e salve.

---

## Se o teste apontar erro

| Mensagem | O que fazer |
|---|---|
| **Chave inválida** | A chave foi copiada pela metade ou apagada. Copie de novo em Credenciais. |
| **O faturamento não está ativado** | Vincule o projeto a uma conta de faturamento no Google Cloud. |
| **A Cloud Vision API não está ativada** | Ative a API e aguarde alguns minutos. |
| **A chave está restrita** | Permita a Cloud Vision API e deixe "Restrições de aplicativo" como "Nenhuma". |
| **Token inválido ou expirado** (iNaturalist) | Gere um novo token em `inaturalist.org/users/api_token`. |
| **Sem conexão** | Verifique a internet ou o firewall da rede. |
