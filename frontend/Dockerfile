FROM python:3.11-slim

WORKDIR /app

# 安装前端依赖（含文件解析所需库）
COPY frontend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 复制前端代码，同时把后端 ingestion 模块也带进来（文件上传解析会用到）
COPY frontend/ .
COPY backend/ ./backend/

EXPOSE 8080
CMD ["chainlit", "run", "app.py", "--host", "0.0.0.0", "--port", "8080"]
