# config.py
import os

# AWS Configuration
AWS_REGION = "us-east-1"

# Lambda Function ARNs (replace placeholders with your actual ARNs or use environment variables)
LAMBDA_ARNS = {
    "optimizePrompt": os.environ.get("OPTIMIZE_PROMPT_ARN", 
                                    "arn:aws:lambda:us-east-1:992382611204:function:image-generator-optimization-optimizeprompt"),
    "outpaintImage": os.environ.get("OUTPAINT_IMAGE_ARN", 
                                    "arn:aws:lambda:us-east-1:992382611204:function:image-generator-optimization-outpaintimage"),
    "getLabels": os.environ.get("GET_LABELS_ARN", 
                                    "arn:aws:lambda:us-east-1:992382611204:function:image-generator-optimization-getlabels"),
    "addLabel": os.environ.get("ADD_LABEL_ARN", 
                                    "arn:aws:lambda:us-east-1:992382611204:function:image-generator-optimization-addlabel"),
    "saveMetadata": os.environ.get("ADD_LABEL_ARN", 
                                    "arn:aws:lambda:us-east-1:992382611204:function:image-generator-optimization-savemetadata"),                               
}

# DynamoDB Table Names
LABELS_TABLE_NAME = os.environ.get("LABELS_TABLE_NAME", "LabelsTable")
PROMPT_TABLE_NAME = os.environ.get("Prompts_TABLE_NAME", "PromptsTable")
S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME", "image-generator-optimization")