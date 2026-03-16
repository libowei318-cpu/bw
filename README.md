# 📊 数据港（603881）每日自动分析邮件

每天晚上 **23:00（北京时间）** 自动抓取行情、调用 Claude AI 分析、发送邮件到您的邮箱。

---

## 🚀 部署步骤（10分钟完成）

### 第一步：Fork / 创建 GitHub 仓库

1. 登录 [GitHub](https://github.com)
2. 新建仓库，例如命名为 `stock-daily-analysis`
3. 将本项目所有文件上传到仓库（保持目录结构）

```
stock-daily-analysis/
├── .github/
│   └── workflows/
│       └── stock_analysis.yml
├── analyze_and_send.py
├── requirements.txt
└── README.md
```

---

### 第二步：配置 GitHub Secrets

进入仓库页面 → **Settings → Secrets and variables → Actions → New repository secret**

依次添加以下 Secrets：

| Secret 名称 | 说明 | 示例 |
|------------|------|------|
| `ANTHROPIC_API_KEY` | Claude API 密钥（[获取地址](https://console.anthropic.com/)） | `sk-ant-...` |
| `EMAIL_SENDER` | 发件人邮箱 | `yourname@gmail.com` |
| `EMAIL_PASSWORD` | 邮箱授权码（非登录密码，见下方说明） | `xxxx xxxx xxxx xxxx` |
| `EMAIL_RECEIVER` | 收件人邮箱（可与发件人相同） | `yourname@gmail.com` |
| `SMTP_HOST` | SMTP 服务器 | `smtp.gmail.com` |
| `SMTP_PORT` | SMTP 端口 | `587` |

---

### 第三步：获取邮箱授权码

#### Gmail（推荐）
1. 开启两步验证：[myaccount.google.com/security](https://myaccount.google.com/security)
2. 生成应用专用密码：搜索"App Passwords" → 选择"Mail" → 复制16位密码
3. `SMTP_HOST` = `smtp.gmail.com`，`SMTP_PORT` = `587`

#### QQ邮箱
1. 邮箱设置 → 账户 → 开启 SMTP 服务 → 获取授权码
2. `SMTP_HOST` = `smtp.qq.com`，`SMTP_PORT` = `587`

#### 163邮箱
1. 设置 → POP3/SMTP → 开启 → 获取授权码
2. `SMTP_HOST` = `smtp.163.com`，`SMTP_PORT` = `587`

---

### 第四步：测试运行

1. 进入仓库 → **Actions** 标签页
2. 选择 **"数据港股票每日分析"** workflow
3. 点击 **"Run workflow"** → 手动触发一次
4. 查看运行日志，确认邮件是否收到

---

## ⏰ 运行时间说明

- **自动运行**：周一至周五，每天 23:00（北京时间）
- **手动触发**：随时可在 Actions 页面点击 Run workflow
- GitHub Actions 免费额度：每月 **2000分钟**，本任务每次约 1 分钟，完全够用

---

## 📧 邮件内容示例

每封邮件包含：
- 📈 当日行情摘要（收盘价、涨跌幅、量价数据）
- 🔍 技术面分析
- 📰 消息面/基本面分析（结合最新新闻）
- ⚠️ 风险提示
- 💡 明日操作建议

---

## 🛠️ 常见问题

**Q: 节假日也会发送吗？**
A: workflow 设置为周一至周五运行。A股节假日停牌时，脚本会抓到上一个交易日数据，邮件中会体现日期。如需精确过滤，可在脚本中加入交易日历判断。

**Q: 如何修改分析的股票？**
A: 在 `analyze_and_send.py` 第74行修改 `fetch_stock_data("sh603881")`，`sh`=上海，`sz`=深圳。

**Q: GitHub Actions 会停止运行吗？**
A: 仓库连续60天无活动时，GitHub 会暂停定时任务。只需定期 push 一次提交即可保持活跃，或在 Actions 页面手动启用。

---

> ⚠️ **免责声明**：本工具仅供学习研究，AI 生成内容不构成投资建议。股市有风险，投资需谨慎。
