import pytest
from unittest.mock import patch, MagicMock
import base64
from PIL import Image
from io import BytesIO

import sys
sys.path.append(r"C:\Users\USER\Desktop\Develop\prompt_engineer")
from app import (
    upload_image,
    optimize_prompt,
    generate_outpainting,
    rate_and_tag,
    save_metadata,
)

@pytest.fixture
def mock_image_base64():
    """Fixture to provide a base64-encoded test image."""
    image = Image.new("RGBA", (100, 100), (255, 0, 0, 255))  # Create a red square image
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")

@pytest.fixture
def mock_lambda_response():
    """Fixture to mock Lambda responses."""
    return {
        "statusCode": 200,
        "generated_image_base64": "mock_base64_generated_image",
        "generated_image_s3_uri": "s3://mock-bucket/mock-key",
    }

@pytest.fixture
def mock_labels_response():
    """Fixture to mock label fetching."""
    return ["Nature", "Sports", "Art", "Travel"]

@patch("app.st.file_uploader")
def test_upload_image(mock_file_uploader, mock_image_base64):
    """Test the image upload functionality."""
    mock_file_uploader.return_value = MagicMock(read=lambda: base64.b64decode(mock_image_base64))
    assert upload_image()  # Should return True if successful

@patch("app.invoke_lambda")
def test_optimize_prompt(mock_invoke_lambda):
    """Test prompt optimization functionality."""
    mock_invoke_lambda.return_value = {
        "statusCode": 200,
        "optimized_prompt": "Enhanced prompt suggestion",
    }
    response = optimize_prompt("original prompt")
    assert response is None  # Optimize prompt does not return, it interacts with UI

@patch("app.invoke_lambda")
def test_generate_outpainting(mock_invoke_lambda, mock_image_base64, mock_lambda_response):
    """Test outpainting generation."""
    mock_invoke_lambda.return_value = mock_lambda_response
    payload = {
        "prompt": "Test prompt",
        "input_image_data": mock_image_base64,
        "height": 512,
        "width": 512,
        "outPaintingMode": "PRECISE",
        "seed": 42,
        "interest": "Sports",
    }
    result = generate_outpainting(
        "Test prompt",
        base64.b64decode(mock_image_base64),
        512,
        512,
        42,
        "Sports",
    )
    mock_invoke_lambda.assert_called_once_with("outpaintImage", payload)
    assert result["statusCode"] == 200
    assert "generated_image_base64" in result
    assert "generated_image_s3_uri" in result

@patch("app.invoke_lambda")
def test_save_metadata(mock_invoke_lambda, mock_lambda_response):
    """Test metadata saving."""
    mock_invoke_lambda.return_value = {"statusCode": 200}
    save_metadata(
        prompt="Test prompt",
        rating=5,
        tags=["Nature", "Sports"],
        interest="Sports",
        seed=42,
        image_s3_uri="s3://mock-bucket/mock-key",
    )
    mock_invoke_lambda.assert_called_once_with(
        "saveMetadata",
        {
            "prompt": "Test prompt",
            "rating": 5,
            "tags": ["Nature", "Sports"],
            "interest": "Sports",
            "seed": 42,
            "image_s3_uri": "s3://mock-bucket/mock-key",
        },
    )

@patch("app.invoke_lambda")
def test_rate_and_tag(mock_invoke_lambda, mock_labels_response):
    """Test image rating and tagging."""
    mock_invoke_lambda.side_effect = [
        {"statusCode": 200, "labels": mock_labels_response},  # Fetch labels
        {"statusCode": 200},  # Add new tag
    ]
    labels = rate_and_tag()
    assert labels is not None
    mock_invoke_lambda.assert_any_call("getLabels", {})
    mock_invoke_lambda.assert_any_call("addLabel", {"label_name": "CustomLabel"})
