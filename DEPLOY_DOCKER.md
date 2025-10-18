# Windows 部屬指引文件

1. 取得使用者權限
```bash
$env:AWS_PROFILE = "default"
```


2. 使用另外設計好的權限附加在使用者上，並取得臨時憑證
```bash
aws sts assume-role `
--role-arn "arn:aws:iam::992382611204:role/Creative360CloudformationDeploy" `
--role-session-name "SessionName" `
--duration-seconds 3600
```


3. 把臨時憑證設定在使用情境
```bash
aws configure --profile assumed-role
```


3. 使用臨時憑證
```bash
$env:AWS_PROFILE = "assumed_role"
```


4. 假設 CI/CD 完成 (Github action after pushed): 我們會把新的推送次數訂為新的 push tag，


5. 部屬各 lambda，透過在 CI/CD 中打包好的 Docker images
```bash
sam deploy --guided --template-file template_docker.yml
```
- 若要部屬最新推送的image，需要取得最新次數的 tag。