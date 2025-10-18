import base64
import boto3
import json
import logging
from io import BytesIO
from PIL import Image
from botocore.exceptions import ClientError

from shared.config import S3_BUCKET_NAME

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# S3 bucket configuration
S3_BASE_PATH = "outpainted-images/"

# Custom Exception
class ImageError(Exception):
    """Custom exception for errors returned by Amazon Titan Image Generator G1"""
    def __init__(self, message):
        self.message = message

def save_image_to_s3(image, bucket_name, s3_key, file_format="PNG"):
    try:
        buffer = BytesIO()
        image.save(buffer, format=file_format)
        buffer.seek(0)

        s3 = boto3.client('s3')
        s3.put_object(
            Bucket=bucket_name,
            Key=s3_key,
            Body=buffer,
            ContentType=f"image/{file_format.lower()}"
        )

        return f"s3://{bucket_name}/{s3_key}"
    except Exception as e:
        logger.error(f"Error saving to S3: {e}")
        raise

def image_to_base64(image, file_format="PNG"):
    buffer = BytesIO()
    image.save(buffer, format=file_format)
    buffer.seek(0)
    return base64.b64encode(buffer.getvalue()).decode('utf-8')

def lambda_handler(event, context):
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    try:
        prompt = event.get('prompt', "Expand the scene")
        model_id = 'amazon.titan-image-generator-v1'
        input_image_data = event.get('input_image_data')
        seed = event.get('seed', 0)
        height = event.get("height", 512)
        width = event.get("width", 512)

        if not input_image_data:
            raise ValueError("input_image_data is required.")

        # Process input image and mask
        mask_process = MaskProcessPipeline(input_image_data)
        mask_result = mask_process.prepare_image_and_mask((width, height))
        resized_image = mask_result.get("resized_image")  # PIL.Image object
        resized_mask_image = mask_result.get("mask_resized_image")  # PIL.Image object

        body = json.dumps({
            "taskType": "OUTPAINTING",
            "outPaintingParams": {
                "text": prompt,
                "image": image_to_base64(resized_image, file_format="PNG"),
                "outPaintingMode": "PRECISE",
                "maskImage": image_to_base64(resized_mask_image, file_format="PNG")
            },
            "imageGenerationConfig": {
                "numberOfImages": 1,
                "height": height,
                "width": width,
                "cfgScale": 8.0,
                "seed": seed
            }
        })

        image_bytes = generate_image(model_id, body)

        generated_image = Image.open(BytesIO(image_bytes))
        resized_image_base64 = image_to_base64(resized_image, file_format="PNG")
        generated_image_base64 = image_to_base64(generated_image, file_format="PNG")

        resized_s3_key = f"{S3_BASE_PATH}{timestamp}/resized_image.png"
        resized_s3_uri = save_image_to_s3(resized_image, S3_BUCKET_NAME, resized_s3_key)

        generated_s3_key = f"{S3_BASE_PATH}{timestamp}/outpainted_image.png"
        generated_s3_uri = save_image_to_s3(generated_image, S3_BUCKET_NAME, generated_s3_key)

        return {
            "statusCode": 200,
            "resized_image_base64": resized_image_base64,
            "generated_image_base64": generated_image_base64,
            "resized_image_s3_uri": resized_s3_uri,
            "generated_image_s3_uri": generated_s3_uri,
            "message": "Images generated and saved successfully."
        }
    except ClientError as err:
        error_msg = err.response["Error"]["Message"]
        logger.error("A client error occurred: %s", error_msg)
        return {"statusCode": 500, "message": f"A client error occurred: {error_msg}"}
    except ImageError as err:
        logger.error("Image generation error: %s", err.message)
        return {"statusCode": 500, "message": err.message}
    except Exception as err:
        logger.error("Unexpected error: %s", str(err))
        return {"statusCode": 500, "message": "An unexpected error occurred."}

def generate_image(model_id, body):
    bedrock = boto3.client(service_name='bedrock-runtime')
    try:
        response = bedrock.invoke_model(
            modelId=model_id,
            body=body,
            accept="application/json",
            contentType="application/json"
        )
        response_body = json.loads(response.get("body").read())
        base64_image = response_body["images"][0]
        return base64.b64decode(base64_image)
    except KeyError:
        raise ImageError("Malformed response: 'images' field not found.")
    except json.JSONDecodeError:
        raise ImageError("Failed to decode JSON response from Titan Image Generator.")

class MaskProcessPipeline:
    def __init__(self, image):
        self.image = self._load_image(image)

    def _load_image(self, image_data):
        image = Image.open(BytesIO(base64.b64decode(image_data)))
        return image.convert("RGBA") if image.mode != "RGBA" else image

    def prepare_image_and_mask(self, output_size):
        """
        將非透明部分縮放到圖片正中間，並讓該區域佔據整張圖片短邊的70%，
        並返回調整後的圖片與遮罩。

        遮罩 (maskImage) 要求每個像素為 (0,0,0) 或 (255,255,255)。
        (0,0,0) = 遮罩內的區域 (不可變)
        (255,255,255) = 遮罩外的區域 (可修改)
        """
        image = self.image

        # 找出非透明區域的邊界
        bbox = image.getbbox()
        if not bbox:
            raise ValueError("Image has no non-transparent region.")

        # 裁切至非透明區域
        cropped_image = image.crop(bbox)

        target_width, target_height = output_size
        shortest_side = min(target_width, target_height)

        # 計算縮放比例，使非透明部分的短邊佔據目標短邊的70%
        scale_factor = (0.7 * shortest_side) / min(cropped_image.width, cropped_image.height)
        new_width = int(cropped_image.width * scale_factor)
        new_height = int(cropped_image.height * scale_factor)

        # 縮放裁切後的圖片
        resized_image = cropped_image.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # 建立目標尺寸的空白畫布（全透明）並置中貼上商品圖
        canvas_image = Image.new("RGBA", (target_width, target_height), (0, 0, 0, 0))
        offset = ((target_width - new_width) // 2, (target_height - new_height) // 2)
        canvas_image.paste(resized_image, offset, resized_image)

        # 建立原始遮罩(使用RGB模式，以便輕鬆設定黑白)
        # 預設全白 (255,255,255) 表示可修改區域
        mask = Image.new("RGB", cropped_image.size, (255, 255, 255))
        for y in range(cropped_image.height):
            for x in range(cropped_image.width):
                # 若該像素非透明，視為「原先有圖案不可變區域」，設定為黑色(0,0,0)
                if cropped_image.getpixel((x, y))[3] > 0:
                    mask.putpixel((x, y), (0, 0, 0))

        # 縮放遮罩
        resized_mask = mask.resize((new_width, new_height), Image.Resampling.NEAREST)

        # 建立目標尺寸的遮罩畫布 (預設全白) 並置中貼上遮罩
        canvas_mask = Image.new("RGB", (target_width, target_height), (255, 255, 255))
        canvas_mask.paste(resized_mask, offset)

        return {
            "resized_image": canvas_image,
            "mask_resized_image": canvas_mask
        }
