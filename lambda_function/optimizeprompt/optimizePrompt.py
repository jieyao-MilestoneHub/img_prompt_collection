import boto3
import json
import logging

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    # Retrieve the original prompt and user feedback from the event
    prompt = event.get('prompt')
    suggestion = event.get('suggestion')

    if not prompt or not suggestion:
        logger.error("Missing 'prompt' or 'suggestion' in the event data")
        return {
            "statusCode": 400,
            "message": "Missing 'prompt' or 'suggestion' in the request."
        }

    # Format the Claude-compatible prompt with proper dialogue structure
    formatted_prompt = f"\n\nHuman: Original prompt was: \"{prompt}\". User feedback: \"{suggestion}\". Provide a new and improved prompt 'in English'.\n\nAssistant:"

    try:
        new_prompt = call_bedrock_claude(formatted_prompt)
        return {
            "statusCode": 200,
            "optimized_prompt": new_prompt
        }
    except RuntimeError as e:
        logger.error(f"Claude model invocation error: {e}")
        return {
            "statusCode": 500,
            "message": f"Error optimizing prompt: {str(e)}"
        }

def call_bedrock_claude(prompt):
    """
    Calls the Claude model on AWS Bedrock to generate an optimized prompt.
    """
    # Model ID for Claude V2
    CLAUDE_MODEL_ID = "anthropic.claude-v2"

    # Initialize Bedrock client
    bedrock = boto3.client('bedrock-runtime')

    # Construct payload for Claude API
    payload = {
        "prompt": prompt,
        "max_tokens_to_sample": 300,
        "temperature": 0.7,
        "top_p": 0.9,
        "stop_sequences": ["\n\nHuman:"]
    }

    body = json.dumps(payload)

    try:
        # Log request for debugging
        logger.info(f"Calling Claude model with payload: {payload}")

        # Invoke Claude model
        response = bedrock.invoke_model(
            modelId=CLAUDE_MODEL_ID,
            body=body,
            accept="application/json",
            contentType="application/json"
        )

        # Parse response
        response_body = json.loads(response['body'].read().decode('utf-8'))
        logger.info(f"Claude response: {response_body}")

        # Extract the completion field
        new_prompt = response_body.get('completion', '').strip()

        if not new_prompt:
            logger.warning("Claude response did not return a valid 'completion'.")
            raise ValueError("Empty response from Claude model.")

        logger.info(f"Generated optimized prompt: {new_prompt}")
        return new_prompt

    except Exception as e:
        logger.error(f"Error invoking Claude model: {e}", exc_info=True)
        raise RuntimeError(f"Failed to call Claude model: {str(e)}")
