import boto3
import hashlib
import logging
from datetime import datetime

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    Save metadata for an outpainting task to DynamoDB.
    Args:
        event (dict): Metadata including prompt, rating, tags, interest, image S3 URI, etc.
    Returns:
        dict: Status and message of the operation.
    """
    # Initialize DynamoDB resource and table
    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table("PromptsTable")  # Ensure this matches your table name

    # Extract metadata from the event
    prompt = event.get("prompt")
    rating = event.get("rating")
    seed = event.get("seed")
    tags = event.get("tags", [])  # Default to an empty list if not provided
    interest = event.get("interest")
    image_s3_uri = event.get("image_s3_uri")  # Add S3 URI of the generated image

    # Validate required fields
    if not prompt or rating is None or not image_s3_uri:
        logger.error("Missing 'prompt', 'rating', or 'image_s3_uri' in the event data")
        return {
            "statusCode": 400,
            "message": "Missing 'prompt', 'rating', or 'image_s3_uri' in the request."
        }

    # Generate a unique hash for the prompt
    prompt_hash = hashlib.sha256(prompt.encode('utf-8')).hexdigest()

    # Create the item to store in DynamoDB
    item = {
        "prompt_id": prompt_hash,  # Primary key in the DynamoDB table
        "prompt": prompt,
        "rating": int(rating),
        "seed": seed or "N/A",  # Default to "N/A" if seed is not provided
        "tags": ", ".join(tags) if tags else "N/A",
        "interest": interest or "N/A",
        "image_s3_uri": image_s3_uri,
        "timestamp": datetime.utcnow().isoformat()
    }

    # Attempt to save the item to DynamoDB
    try:
        response = table.put_item(Item=item)
        logger.info(f"DynamoDB response: {response}")
        return {
            "statusCode": 200,
            "message": "Metadata saved successfully.",
            "data": {
                "prompt_id": prompt_hash,
                "timestamp": item["timestamp"]
            }
        }
    except Exception as e:
        logger.error(f"Error saving metadata to DynamoDB: {str(e)}")
        return {
            "statusCode": 500,
            "message": f"Error saving metadata: {str(e)}"
        }
