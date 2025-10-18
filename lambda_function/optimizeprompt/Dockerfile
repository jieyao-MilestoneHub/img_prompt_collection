# 基於 AWS Lambda 提供的 Python 映像
FROM public.ecr.aws/lambda/python:3.11

WORKDIR /var/task

# 引入共享文件
COPY ../../shared /var/task/shared

# 拷貝當前 Lambda 函數的代碼
COPY . .

RUN pip install -r requirements.txt --target .

# 指定 Lambda 函數的入口點
CMD ["lambda_function.optimizeprompt.optimizePrompt.lambda_handler"]