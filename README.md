# 网球排名获取工具

每天自动获取 ATP 男子单打和 WTA 女子单打最新排名，保存为 CSV 文件。

输出字段：**排名**、**球员姓名**、**积分**

---

## 第一步：确认已安装 Python

打开终端（Terminal），输入：

```bash
python3 --version
```

如果看到类似 `Python 3.11.x`，说明已安装。若没有，请前往 [python.org](https://www.python.org/downloads/) 下载安装。

---

## 第二步：进入项目目录

```bash
cd "/Users/shirleyzhao/Desktop/vibe coding projects/atp-rankings"
```

---

## 第三步：创建虚拟环境（推荐）

虚拟环境可以隔离项目依赖，避免和其他项目冲突。

```bash
python3 -m venv venv
source venv/bin/activate
```

激活后，终端提示符前会出现 `(venv)`。

---

## 第四步：安装依赖

```bash
pip install -r requirements.txt
```

---

## 第五步：运行程序

### 方式 A：命令行导出 CSV

```bash
python fetch_rankings.py
```

运行成功后，会在 `output/` 文件夹生成两个文件：

- `atp_rankings_2026-06-10.csv` — 男子排名
- `wta_rankings_2026-06-10.csv` — 女子排名

用 Excel 或 Numbers 直接打开即可查看。

### 方式 B：打开网页查看排名

最简单的方式：直接双击项目里的 `start.command` 文件。它会自动启动网站并打开浏览器。

也可以在终端手动启动：

```bash
python app.py
```

启动后会自动打开浏览器。也可以手动打开终端里显示的本地地址，默认是：**http://127.0.0.1:5050**

如果 5050 被占用，程序会自动尝试后面的端口，例如 5051、5052。
也可以手动指定端口：

```bash
PORT=5055 python app.py
```

网页标题为「网球资讯 for YY」，可切换男子 / 女子排名，并点击刷新按钮获取最新数据。

网页还提供「网球问答助手」，可以向 AI 提问网球相关问题。

---

## 配置 OpenRouter API Key（网球问答功能）

### 第一步：获取 API Key

1. 打开 [OpenRouter 官网](https://openrouter.ai/)
2. 注册并登录
3. 进入 [API Keys 页面](https://openrouter.ai/settings/keys)
4. 点击创建新 Key，复制生成的密钥（通常以 `sk-or-` 开头）

### 第二步：把 Key 写入项目

在项目根目录执行：

```bash
cp .env.example .env
```

用文本编辑器打开 `.env` 文件，把内容改成：

```env
OPENROUTER_API_KEY=你的真实API密钥
OPENROUTER_MODEL=google/gemini-2.5-flash
```

注意：
- 把 `你的真实API密钥` 替换成你从 OpenRouter 复制的 Key
- `.env` 文件不会被提交到 Git，密钥是安全的
- `OPENROUTER_MODEL` 可以换成其他模型，在 [OpenRouter 模型列表](https://openrouter.ai/models) 查看

### 第三步：重启网页服务

如果 `python app.py` 已经在运行，先按 `Ctrl + C` 停止，再重新运行：

```bash
python app.py
```

然后在网页的「网球问答助手」里输入问题，点击「提问」即可。

---

## 常用参数

```bash
# 只获取男子排名
python fetch_rankings.py --type men

# 只获取女子排名
python fetch_rankings.py --type women

# 男子和女子都获取（默认）
python fetch_rankings.py --type both

# 获取前 50 名
python fetch_rankings.py --players 50

# 指定输出文件路径（仅单独获取男子或女子时可用）
python fetch_rankings.py --type women --output output/女子排名.csv
```

---

## 第六步：设置每天自动运行（macOS）

在终端执行：

```bash
crontab -e
```

在文件末尾添加一行（每天早上 8 点运行）：

```cron
0 8 * * * cd "/Users/shirleyzhao/Desktop/vibe coding projects/atp-rankings" && ./venv/bin/python fetch_rankings.py
```

保存退出后，系统会每天自动抓取最新排名。

---

## 项目结构

```
atp-rankings/
├── app.py              # Web 服务（前端 + API）
├── chat_service.py     # OpenRouter 网球问答
├── fetch_rankings.py   # 排名抓取逻辑
├── .env.example        # API Key 配置示例
├── templates/          # 网页模板
├── static/             # 网页样式和脚本
├── requirements.txt    # 依赖列表
├── README.md           # 说明文档
├── output/             # CSV 输出目录（运行后自动生成）
└── venv/               # 虚拟环境（第三步创建）
```

---

## 数据来源

排名数据来自 [Tennis Explorer](https://www.tennisexplorer.com/)：

- 男子：[ATP 排名](https://www.tennisexplorer.com/ranking/atp-men/)
- 女子：[WTA 排名](https://www.tennisexplorer.com/ranking/wta-women/)

与官方排名同步更新（通常每周一更新）。
