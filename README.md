# 非结构化医学报告结构化系统

一个本地运行的医学报告结构化演示项目。前端使用 Vite + Vue3，后端使用 Flask 提供 API，文本预处理、规则抽取和 jieba 分词仍然在 Python 本地执行。

## 功能

- 文本预处理：清理无效字符、语气词、重复词、常见错别字
- 智能分句与分词：使用 jieba，并加载医学词典避免术语被拆分
- 术语标准化：将口语表达转换为标准医学术语
- 信息抽取：症状、时长、检查指标、数值、单位、诊断
- 单位补全：根据检查指标自动补全常见默认单位
- 前端界面：Vite/Vue3 工作台风格，支持复制 JSON、打印报告、查看分词

## 本地启动

这个项目不需要部署到远程服务器；只要在你的电脑本地同时启动后端 API 和 Vite 前端即可。

### 1. 启动 Python 后端

```powershell
cd C:\Users\zcy\Desktop\年度项目\medical-report-structurer
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

如果你的虚拟环境像当前项目一样是 `bin` 目录，可以改用：

```powershell
.\.venv\bin\Activate.ps1
python app.py
```

后端地址：

```text
http://127.0.0.1:5000
```

### 2. 另开一个终端启动 Vite 前端

```powershell
cd C:\Users\zcy\Desktop\年度项目\medical-report-structurer
npm install
npm run dev
```

浏览器打开：

```text
http://localhost:5173/
```

Vite 会把前端发出的 `/api/parse` 请求代理到 `http://127.0.0.1:5000`，所以 jieba 分词功能仍然走本地 Python 后端。

## 打包预览

```powershell
npm run build
python app.py
```

打包后也可以通过 Flask 访问构建产物，但日常开发推荐使用 `npm run dev`。
