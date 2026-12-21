# enterprise-policy-assistant

企业制度问答助手（学习项目）。目标：把公司制度 Markdown 切成条款 → 建索引 → 用检索回答"报销几天内要提交"这类问题。

## 进度

- [x] Day 2：读 `data/` 下制度文件，按 `##` 小标题切条款并打印
- [x] Day 3：内存向量检索、带引用问答和证据不足提示
- [x] Day 4：用 FastAPI 提供健康检查和问答接口
- [x] Day 5：固定 12 道评测题并保存向量检索基线

## 运行

在项目根目录用 PowerShell 创建环境并安装依赖，已有 `.venv` 可以继续使用。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install langchain-core langchain-huggingface sentence-transformers langchain-openai python-dotenv fastapi uvicorn
```

仅运行向量检索，查看报销和年假两题的前三条候选及分数。首次运行会下载 `BAAI/bge-small-zh-v1.5`。

```powershell
.\.venv\Scripts\python.exe -X utf8 search.py
```

运行问答前，在项目根目录的 `.env` 中填入 `DEEPSEEK_API_KEY=你的密钥`。脚本依次运行五道题，并打印送给模型的资料、回答和引用。[Day 3 五题实测记录](eval/day3-baseline.md)

```powershell
.\.venv\Scripts\python.exe -X utf8 ask.py
```

### 浏览器调用接口

填写 `.env` 后启动服务，等终端显示 `Application startup complete`。服务启动时构建一次内存索引。

```powershell
.\.venv\Scripts\python.exe -X utf8 -m uvicorn main:app
```

打开 [本地接口文档](http://127.0.0.1:8000/docs)。展开接口，点击 **Try it out**，填写内容后点击 **Execute**。

- `GET /health` 无请求体，实测 HTTP `200`，返回 `{"status":"ok"}`。
- `POST /chat` 输入 `{"question":"出差后多久要报销？"}`，实测 HTTP `200`，返回 `{"answer":"出差结束后 7 天内提交报销申请。","citations":["travel-policy-01"]}`。
- 输入 `{"question":"   "}`，实测 HTTP `422`，错误类型 `string_too_short`。去除首尾空白后超过 500 字符时同样返回 `422`，错误类型 `string_too_long`。

### 重跑检索评测

```powershell
.\.venv\Scripts\python.exe -X utf8 evaluate.py --dataset eval/cases.json --retriever vector
```

终端显示每道题的候选和命中情况，以及总命中数和漏检题号。需要另存逐题 JSON 时，增加 `--output eval/current-vector.json`。[评测口径及历次结果](eval/report.md)

## 目录

```text
data/           制度 Markdown，一个 `##` 一条规定
ingest.py       加载、按标题切分并返回条款
search.py       建立内存向量索引，打印检索候选
ask.py          用检索结果生成问答并检查引用编号
main.py         FastAPI 服务入口
evaluate.py     检索评测入口
eval/           保留固定题目和实测结果
```
