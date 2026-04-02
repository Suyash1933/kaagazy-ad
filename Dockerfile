FROM public.ecr.aws/lambda/python:3.12

# Copy requirements
COPY requirements.txt .
RUN pip install -r requirements.txt --target "${LAMBDA_TASK_ROOT}"

# Copy application code
COPY src/ ${LAMBDA_TASK_ROOT}/

# Set handler
CMD ["handler.handler"]