import streamlit as st
from PIL import Image
from io import BytesIO
import base64
from utils.aws_lambda import invoke_lambda
from utils.session_state import initialize_session_state
from constants.dimensions import DIMENSIONS_OPTIONS

# Initialize session state
initialize_session_state()

def upload_image():
    """Handle image upload, convert to RGBA format, and store in session state."""
    uploaded_image = st.file_uploader(
        "上傳去背圖",
        type=["png", "jpg", "jpeg"],
        key="main_image"
    )
    if uploaded_image:
        # 讀取上傳的圖片
        image_data = uploaded_image.read()
        pil_image = Image.open(BytesIO(image_data))

        # 確保圖片是 RGBA 格式
        if pil_image.mode != "RGBA":
            pil_image = pil_image.convert("RGBA")

        # 存儲圖片為 PNG 格式的字節流
        buffer = BytesIO()
        pil_image.save(buffer, format="PNG")
        buffer.seek(0)

        # 存入 session state
        st.session_state["input_image_data"] = buffer.getvalue()
        st.session_state["uploaded_image_name"] = uploaded_image.name
        return True
    elif st.session_state.get("input_image_data"):
        st.info(f"使用先前上傳的圖片: {st.session_state['uploaded_image_name']}")
        return True
    else:
        st.warning("請上傳要填補的去背圖。")
        return False

def image_to_base64(image_data):
    """Convert image bytes to base64 string."""
    return base64.b64encode(image_data).decode("utf-8")

def select_interest():
    """讓用戶選擇他們的興趣領域，存儲到 session state。"""
    interests = ["運動體育", "電競/漫畫", "戶外旅遊", "寵物", "嬰幼保健"]
    selected = st.radio("選擇興趣:", interests, index=0)
    st.session_state["selected_interest"] = selected
    return selected

def get_prompt():
    """讓用戶輸入提示詞，存儲到 session state。"""
    st.session_state["outpaint_prompt"] = st.text_input(
        "生成圖片的提示詞 (限制: 512個英文字元以內)",
        st.session_state.get("outpaint_prompt", ""),
        max_chars=512
    )
    return st.session_state["outpaint_prompt"]

def optimize_prompt_after_generation(prompt):
    """生成優化後的提示詞，根據用戶的建議進行修改。"""
    if st.checkbox("是否要優化提示詞？"):
        st.subheader("優化您的提示詞")
        suggestion = st.text_area("請留下您的建議:", "")

        if st.button("生成優化後的提示詞"):
            if suggestion:
                payload = {"prompt": prompt, "suggestion": suggestion}
                response = invoke_lambda("optimizePrompt", payload)

                if response and response.get("statusCode") == 200:
                    optimized_prompt = response.get("optimized_prompt", "")
                    st.success("優化後的提示詞:")
                    st.write(optimized_prompt)

                    if st.button("使用此優化後的提示詞"):
                        st.session_state["outpaint_prompt"] = optimized_prompt
                        st.success("已使用優化後的提示詞。")
                else:
                    st.error(response.get("message", "Failed to optimize prompt."))
            else:
                st.warning("請輸入建議來優化提示詞。")

def select_dimensions():
    """用戶選擇輸出圖片尺寸，存儲到 session state。"""
    # 提取所有可用的 dimension labels
    dimension_labels = [option["label"] for option in DIMENSIONS_OPTIONS]

    # 取得 session_state 中存儲的選擇，如果不存在則設置預設值
    selected_label = st.session_state.get("selected_dimension_label", dimension_labels[0])

    # 使用 next() 確保 selected_label 存在於 dimension_labels 中
    selected_label = next(
        (label for label in dimension_labels if label == selected_label),
        dimension_labels[0]  # 如果找不到，回退至預設值
    )

    # 顯示選擇框
    selected_dimension_label = st.selectbox(
        "選出圖片尺寸:",
        dimension_labels,
        index=dimension_labels.index(selected_label)
    )

    # 更新 session_state
    st.session_state["selected_dimension_label"] = selected_dimension_label

    # 返回對應的尺寸數據
    selected_dimension = next(
        item for item in DIMENSIONS_OPTIONS if item["label"] == selected_dimension_label
    )
    return selected_dimension["width"], selected_dimension["height"]

def generate_outpainting(prompt, image_data, height, width, seed, interest):
    """Trigger outpainting Lambda function."""

    print(f"prompt: {prompt}, prompt type: {type(prompt)}")
    print(f"image_data, prompt type: {type(image_data)}")
    print(f"height: {height}, height type: {type(height)}")
    print(f"width: {width}, width type: {type(width)}")
    print(f"seed: {seed}, seed type: {type(seed)}")
    print(f"interest: {interest}, interest type: {type(interest)}")

    if image_data:
        # 將圖片數據轉換為 Base64 格式
        image_base64 = image_to_base64(image_data)

        # 構建 Payload
        payload = {
            "prompt": prompt,
            "input_image_data": image_base64,
            "height": int(height),
            "width": int(width),
            "seed": seed,
            "interest": interest
        }

        # 調用 Lambda 函數
        result = invoke_lambda("outpaintImage", payload)
        return result
    else:
        st.warning("請先上傳圖片。")
        return None

def display_images(original_image_data, generated_image_base64):
    """顯示原圖與生成圖，並並排呈現。"""
    st.subheader("原圖及生成圖")
    col1, col2 = st.columns(2)

    with col1:
        original_image = Image.open(BytesIO(original_image_data))
        st.image(original_image, caption="Original Image", use_column_width=True)

    with col2:
        generated_image_bytes = base64.b64decode(generated_image_base64)
        generated_image = Image.open(BytesIO(generated_image_bytes))
        st.image(generated_image, caption="Generated Outpainted Image", use_column_width=True)

def save_metadata(prompt, rating, tags, interest, seed, image_s3_uri):
    """將元數據儲存到後端，通過 Lambda 調用。"""
    save_payload = {
        "prompt": prompt,
        "rating": rating,
        "tags": tags,
        "interest": interest,
        "seed": seed,
        "image_s3_uri": image_s3_uri
    }
    save_result = invoke_lambda("saveMetadata", save_payload)
    if save_result and save_result.get("statusCode") == 200:
        st.success("Outpainting saved successfully!")
    else:
        st.error(save_result.get("message", "Unknown error"))

# --- Streamlit UI ---
st.title("Outpainting Prompt Engineer")

# 步驟 1: 圖片上傳
upload_success = upload_image()

if upload_success:
    # 步驟 2: 選擇興趣
    selected_interest = select_interest()

    # 步驟 3: 輸入提示詞
    outpaint_prompt = get_prompt()

    # 步驟 4: 輸入隨機種子值
    seed = st.number_input("輸入隨機值 (可選):", value=42, min_value=0)

    # 步驟 5: 選擇圖片尺寸
    outpaint_width, outpaint_height = select_dimensions()

    # 步驟 6: 生成圖片
    if st.button("生成圖片"):
        image_data = st.session_state.get("input_image_data")
        result = generate_outpainting(
            st.session_state["outpaint_prompt"],
            image_data,
            outpaint_height,
            outpaint_width,
            seed,
            selected_interest
        )

        if result and result.get("statusCode") == 200:
            st.success("Outpainted image generated successfully!")
            st.session_state["generated_image_data"] = result.get("generated_image_base64")
            st.session_state["generated_image_s3_uri"] = result.get("generated_image_s3_uri")
            st.session_state["image_generated"] = True
        else:
            st.error(result.get("message", "Unknown error"))

    # 步驟 7: 顯示圖片與其他功能
    if st.session_state.get("image_generated"):
        display_images(
            st.session_state["input_image_data"],
            st.session_state["generated_image_data"]
        )
        # 優化提示詞
        optimize_prompt_after_generation(st.session_state["outpaint_prompt"])

        # 評分與標籤
        st.subheader("評分與標籤")
        rating = st.slider("請評分 (1-10)", 1, 10, 5)
        tags = st.text_input("新增標籤 (以逗號分隔):")

        if st.button("保存以上內容"):
            save_metadata(
                st.session_state["outpaint_prompt"],
                rating,
                tags.split(","),
                selected_interest,
                seed,
                st.session_state["generated_image_s3_uri"]
            )