"""
数据港（603881）每日股票分析 + 邮件发送
GitHub Actions 自动运行
"""

import os
import smtplib
import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ─────────────────────────────────────────
# 1. 抓取股票数据（新浪财经，无需 API Key）
# ─────────────────────────────────────────

def fetch_stock_data(symbol="sh603881"):
    """从新浪财经抓取实时/收盘行情"""
    url = f"https://hq.sinajs.cn/list={symbol}"
    req = urllib.request.Request(url, headers={
        "Referer": "https://finance.sina.com.cn",
        "User-Agent": "Mozilla/5.0"
    })
    with urllib.request.urlopen(req, timeout=10) as resp:
        raw = resp.read().decode("gbk")

    # 解析逗号分隔字段
    data_str = raw.split('"')[1]
    fields = data_str.split(",")

    return {
        "name":        fields[0],          # 股票名称
        "open":        float(fields[1]),   # 今日开盘
        "close_prev":  float(fields[2]),   # 昨日收盘
        "current":     float(fields[3]),   # 当前价/收盘价
        "high":        float(fields[4]),   # 今日最高
        "low":         float(fields[5]),   # 今日最低
        "volume":      int(fields[8]),     # 成交量（手）
        "amount":      float(fields[9]),   # 成交额（元）
        "date":        fields[30],         # 日期
        "time":        fields[31],         # 时间
    }


def fetch_news(keyword="数据港"):
    """从百度新闻RSS抓取相关新闻（最近5条）"""
    encoded = urllib.parse.quote(keyword)
    url = f"https://news.baidu.com/ns?word={encoded}&tn=news&cl=2&rn=5&ct=1"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        # 简单提取标题（正式项目可用 BeautifulSoup）
        import re
        titles = re.findall(r'<a[^>]+class="news-title[^"]*"[^>]*>([^<]+)</a>', html)
        return titles[:5] if titles else ["暂无最新新闻"]
    except Exception:
        return ["新闻获取失败，请手动查看"]


# ─────────────────────────────────────────
# 2. 调用 Claude API 生成分析报告
# ─────────────────────────────────────────

def generate_analysis(stock: dict, news: list) -> str:
    """调用 Claude API 生成专业分析研判"""
    api_key = os.environ["ANTHROPIC_API_KEY"]

    change = stock["current"] - stock["close_prev"]
    change_pct = (change / stock["close_prev"]) * 100
    turnover = stock["amount"] / 1e8  # 亿元

    news_text = "\n".join(f"- {n}" for n in news)

    prompt = f"""你是一位专业的A股投资分析师，请对以下数据港（603881）的今日行情进行分析研判，输出一封结构清晰的分析邮件正文（HTML格式）。

## 今日行情数据（{stock['date']}）
- 股票名称：{stock['name']}（603881）
- 收盘价：{stock['current']:.2f} 元
- 涨跌幅：{change_pct:+.2f}%（{change:+.2f} 元）
- 今日开盘：{stock['open']:.2f} 元
- 昨日收盘：{stock['close_prev']:.2f} 元
- 今日最高：{stock['high']:.2f} 元
- 今日最低：{stock['low']:.2f} 元
- 成交量：{stock['volume']//100:,} 手
- 成交额：{turnover:.2f} 亿元

## 近期相关新闻
{news_text}

## 输出要求
请输出完整的HTML邮件正文，包含以下模块：
1. **今日行情摘要** - 一句话概括今日表现
2. **技术面分析** - 量价关系、短期趋势判断
3. **基本面/消息面** - 结合新闻分析潜在影响
4. **风险提示** - 需关注的风险点
5. **明日操作建议** - 持有/观望/逢低关注等（注明仅供参考，不构成投资建议）

风格要求：专业、简洁、有观点，避免模棱两可。使用中文。HTML中使用内联CSS美化样式。"""

    import json as _json
    payload = _json.dumps({
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 2000,
        "messages": [{"role": "user", "content": prompt}]
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01"
        }
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = _json.loads(resp.read().decode("utf-8"))

    return result["content"][0]["text"]


# ─────────────────────────────────────────
# 3. 发送邮件
# ─────────────────────────────────────────

def send_email(html_body: str, stock: dict):
    """发送 HTML 格式分析邮件"""
    sender   = os.environ["EMAIL_SENDER"]
    password = os.environ["EMAIL_PASSWORD"]
    receiver = os.environ["EMAIL_RECEIVER"]
    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))

    change_pct = (stock["current"] - stock["close_prev"]) / stock["close_prev"] * 100
    emoji = "📈" if change_pct >= 0 else "📉"
    subject = (
        f"{emoji} 数据港（603881）每日分析 | "
        f"{stock['current']:.2f}元 {change_pct:+.2f}% | {stock['date']}"
    )

    # 完整邮件 HTML 包装
    full_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
  body {{ font-family: -apple-system, 'PingFang SC', Arial, sans-serif;
         background:#f4f6f9; margin:0; padding:20px; }}
  .container {{ max-width:680px; margin:0 auto; background:#fff;
               border-radius:12px; overflow:hidden;
               box-shadow:0 2px 12px rgba(0,0,0,0.08); }}
  .header {{ background:linear-gradient(135deg,#1a1a2e,#16213e);
             color:#fff; padding:24px 32px; }}
  .header h1 {{ margin:0; font-size:22px; }}
  .header .meta {{ margin-top:8px; opacity:0.75; font-size:13px; }}
  .price-bar {{ display:flex; gap:24px; padding:20px 32px;
                background:#f8fafc; border-bottom:1px solid #eee; }}
  .price-item {{ text-align:center; }}
  .price-item .val {{ font-size:22px; font-weight:700; }}
  .price-item .lbl {{ font-size:12px; color:#888; margin-top:2px; }}
  .up {{ color:#e74c3c; }} .down {{ color:#2ecc71; }}
  .body {{ padding:24px 32px; }}
  .footer {{ padding:16px 32px; background:#f8fafc;
             font-size:12px; color:#aaa; text-align:center; }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>📊 数据港（603881）每日分析研判</h1>
    <div class="meta">生成时间：北京时间 {datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')} · 由 Claude AI 自动生成</div>
  </div>
  <div class="price-bar">
    <div class="price-item">
      <div class="val {'up' if stock['current']>=stock['close_prev'] else 'down'}">{stock['current']:.2f}</div>
      <div class="lbl">收盘价（元）</div>
    </div>
    <div class="price-item">
      <div class="val {'up' if change_pct>=0 else 'down'}">{change_pct:+.2f}%</div>
      <div class="lbl">涨跌幅</div>
    </div>
    <div class="price-item">
      <div class="val">{stock['high']:.2f}</div>
      <div class="lbl">今日最高</div>
    </div>
    <div class="price-item">
      <div class="val">{stock['low']:.2f}</div>
      <div class="lbl">今日最低</div>
    </div>
    <div class="price-item">
      <div class="val">{stock['amount']/1e8:.2f}亿</div>
      <div class="lbl">成交额</div>
    </div>
  </div>
  <div class="body">
    {html_body}
  </div>
  <div class="footer">
    ⚠️ 本邮件由 AI 自动生成，仅供参考，不构成任何投资建议。投资有风险，入市需谨慎。
  </div>
</div>
</body>
</html>
""".replace("change_pct", str(round(change_pct, 2)))

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = sender
    msg["To"]      = receiver
    msg.attach(MIMEText(full_html, "html", "utf-8"))

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, receiver, msg.as_string())
    print(f"✅ 邮件已发送至 {receiver}")


# ─────────────────────────────────────────
# 4. 主流程
# ─────────────────────────────────────────

if __name__ == "__main__":
    print("📡 抓取数据港行情...")
    stock = fetch_stock_data("sh603881")
    print(f"   {stock['name']} {stock['current']:.2f} | 日期：{stock['date']}")

    print("📰 抓取相关新闻...")
    news = fetch_news("数据港 603881")

    print("🤖 调用 Claude 生成分析报告...")
    analysis_html = generate_analysis(stock, news)

    print("📧 发送邮件...")
    send_email(analysis_html, stock)
    print("🎉 完成！")
