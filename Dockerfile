# 基於輕量級的 python 映像
FROM python:3.9-slim

# 設定工作目錄
WORKDIR /app

# 複製 requirements.txt
COPY requirements.txt /app/

# 安裝 Python 依賴
RUN pip install --no-cache-dir -r requirements.txt

# 複製項目文件到容器
COPY . /app/

# 暴露 Streamlit 默認端口
EXPOSE 8501

# 設定 Streamlit 的運行配置（禁用 CORS，啟用 XSRF 保護）
ENV STREAMLIT_SERVER_ENABLECORS=false
ENV STREAMLIT_SERVER_ENABLEXSRFPROTECTION=true

# 啟動命令
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]