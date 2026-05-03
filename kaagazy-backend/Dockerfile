FROM public.ecr.aws/lambda/python:3.12

# Copy requirements and install dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install -r ${LAMBDA_TASK_ROOT}/requirements.txt --target "${LAMBDA_TASK_ROOT}"

# Copy application code
COPY app/ ${LAMBDA_TASK_ROOT}/app/

# Create Lambda handler wrapper
RUN echo 'from mangum import Mangum' > ${LAMBDA_TASK_ROOT}/handler.py && \
    echo 'from app.main import app' >> ${LAMBDA_TASK_ROOT}/handler.py && \
    echo 'handler = Mangum(app, lifespan="off")' >> ${LAMBDA_TASK_ROOT}/handler.py

# Set the CMD to the handler
CMD ["handler.handler"]