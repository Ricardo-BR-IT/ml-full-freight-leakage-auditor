# ML-Full-Freight-Leakage-Auditor (MERCADOLIVRE)

Automatically reconciles Mercado Envios Full/Flex freight deductions against actual order weights and dimensions to identify and recover overcharged shipping fees. Prevents margin erosion by flagging discrepancies between calculated shipping costs and actual platform deductions in real-time.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadolivre/ml-full-freight-leakage-auditor
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadolivre/ml-full-freight-leakage-auditor/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadolivre/ml-full-freight-leakage-auditor`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/ml-full-freight-leakage-auditor/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
