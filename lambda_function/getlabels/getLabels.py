import boto3
import logging

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    # Initialize DynamoDB resource and table
    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table("LabelsTable")  # Replace with your actual table name

    try:
        # Scan the table to get all labels
        response = table.scan()
        labels = [item["label_name"] for item in response.get("Items", [])]
        
        return {
            "statusCode": 200,
            "labels": labels
        }
    except Exception as e:
        logger.error(f"Error retrieving labels: {str(e)}")
        return {
            "statusCode": 500,
            "message": f"Error retrieving labels: {str(e)}"
        }
