from __future__ import annotations
from pptx.enum.shapes import PP_PLACEHOLDER
import io
import os
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List

from PIL import Image
from pydantic import BaseModel, Field

from google import genai
from google.genai import types

from pptx import Presentation
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.enum.shapes import PP_PLACEHOLDER

# ==========================================================
# CONFIG
# ==========================================================

DEFAULT_TEMPLATE = Path("analysis/templates/template.pptx")
DEFAULT_MODEL = "gemini-3.5-flash-lite"

SUPPORTED_IMAGE_EXTENSIONS = {
    ".png",
    
}

GOOGLE_API_KEY = ""

if GOOGLE_API_KEY is None:
    raise RuntimeError("GOOGLE_API_KEY not found.")

client = genai.Client(api_key=GOOGLE_API_KEY)


# ==========================================================
# GEMINI OUTPUT MODEL
# ==========================================================


class SlideInsight(BaseModel):


    insight: str = Field(
        description="Đoạn phân tích 2-3 câu."
    )

    key_points: list[str] = Field(
        description="3 - 6 bullet chính.",
        min_length=3,
        max_length=6,
    )


# ==========================================================
# IMAGE
# ==========================================================
def get_slide_title(slide):

    for shape in slide.shapes:

        if not getattr(shape, "has_text_frame", False):
            continue

        try:

            if (
                shape.placeholder_format.type
                == PP_PLACEHOLDER.TITLE
            ):
                return shape.text.strip()

        except Exception:
            pass

    for shape in slide.shapes:

        if getattr(shape, "has_text_frame", False):

            text = shape.text.strip()

            if text:

                return text

    return ""

def natural_sort_key(path):

    text = Path(path).name.lower()

    return [
        int(x) if x.isdigit() else x
        for x in re.split(r"(\d+)", text)
    ]


def list_images(folder):

    folder = Path(folder)

    images = [
        x
        for x in folder.iterdir()
        if (
            x.is_file()
            and x.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
        )
    ]

    images = [
    folder / "side_by_side_tong_phi_va_btbhg.png",
    folder / "lineplot_12_nghiep_vu_btbhg_all_years",
    folder / "lineplot_12_nghiep_vu_btbhg_all_years.png",
    folder / "lineplot_nhom_1.png",
    folder / "lineplot_nhom_2.png",
    folder / "lineplot_top_7_phi_bhg_dn.png",
    folder / "lineplot_bottom_7_phi_bhg_dn.png",
    folder / "lineplot_top_7_bt_bhg_dn.png",
    folder / "lineplot_bottom_7_phi_bhg_dn.png",
    folder / "lineplot_ty_le_bt_phi_nhom_1_dn.png",
    folder / "lineplot_ty_le_bt_phi_nhom_2_dn.png"
]

    if len(images) == 0:
        raise ValueError("No image found.")

    return images


# ==========================================================
# PPT
# ==========================================================


def remove_slide(prs, index):

    slide_id = prs.slides._sldIdLst[index]

    rId = slide_id.rId

    prs.part.drop_rel(rId)

    del prs.slides._sldIdLst[index]


def remove_unused_slides(prs):
    """
    Remove slide 13 then slide 6.

    (remove larger index first)
    """

    remove_slide(prs, 12)

    remove_slide(prs, 5)


# ==========================================================
# SHAPE
# ==========================================================


def picture_shapes(slide):

    result = []

    for shape in slide.shapes:

        if getattr(shape, "is_placeholder", False):

            try:

                if shape.placeholder_format.type == PP_PLACEHOLDER.PICTURE:
                    result.append(shape)

            except Exception:
                pass

        elif shape.shape_type == 13:
            result.append(shape)

    result.sort(
        key=lambda s: s.left
    )

    return result


def textbox_shapes(slide):

    boxes = []

    for shape in slide.shapes:

        if getattr(shape, "has_text_frame", False):
            boxes.append(shape)

    return boxes


# ==========================================================
# TEXT
# ==========================================================


def replace_text(shape, text):

    tf = shape.text_frame

    p = tf.paragraphs[0]

    if len(p.runs):

        run = p.runs[0]

    else:

        run = p.add_run()

    run.text = (
        text
        .replace("\n", "\v")
    )

    for para in tf.paragraphs[1:]:

        for r in para.runs:

            r.text = ""

    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE


def crop_image(image_path, ratio):

    img = Image.open(image_path)

    w, h = img.size

    r = w / h

    if r > ratio:

        new_w = int(h * ratio)

        left = (w - new_w) // 2

        img = img.crop(
            (
                left,
                0,
                left + new_w,
                h,
            )
        )

    elif r < ratio:

        new_h = int(w / ratio)

        top = (h - new_h) // 2

        img = img.crop(
            (
                0,
                top,
                w,
                top + new_h,
            )
        )

    buffer = io.BytesIO()

    img.save(buffer, format="PNG")

    buffer.seek(0)

    return buffer

# ==========================================================
# GEMINI
# ==========================================================

def build_prompt(image_count: int, slide_title):

    if image_count == 1:

        return f"""
Bạn là chuyên gia phân tích dữ liệu bảo hiểm.

Nhiệm vụ:

Đọc biểu đồ và title {slide_title}



Viết:

2. 3 - 6 bullet point insight


Yêu cầu:

- Chỉ dùng thông tin nhìn thấy, có thể kết hợp thêm thông tin chung về thị trường bảo hiểm/theo năm
- Không suy diễn số liệu.
- Phân tích dựa trên title và chart
- insight 1-3 câu cho mỗi bullet.
- 3 - 6 bullet.
- tổng số từ cho toàn bộ bullet trong khoảng 40 - 120 từ
- tiếng Việt.
"""

    return """
Bạn là chuyên gia phân tích dữ liệu bảo hiểm.

Bạn được cung cấp 2 biểu đồ thuộc cùng một slide.

Hãy phân tích từng biểu đồ và so sánh 2 biểu đồ nếu có thể.

Viết:


2. 3-6 bulletpoint insight


Yêu cầu:

- So sánh nếu phù hợp.
- Không tự bịa số liệu.
- Chỉ dùng thông tin nhìn thấy.

- insight 2-3 câu/bullet.
- 3 - 6 bullet.
- tiếng Việt.
"""


# ==========================================================
# IMAGE -> GEMINI PART
# ==========================================================

def image_part(path: Path):

    suffix = path.suffix.lower()

    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }[suffix]

    return types.Part.from_bytes(
        data=path.read_bytes(),
        mime_type=mime,
    )


# ==========================================================
# LIMIT
# ==========================================================

def limit_words(text, maximum):

    words = text.split()

    if len(words) <= maximum:

        return text

    return " ".join(words[:maximum])


def sanitise_output(result: SlideInsight):

    points = []

    for p in result.key_points[:3]:

        points.append(limit_words(p, 18))

    while len(points) < 3:

        points.append(
            "Không đủ thông tin để kết luận."
        )

    return SlideInsight(


        insight=limit_words(
            result.insight,
            120,
        ),

        key_points=points,

    )


# ==========================================================
# AI
# ==========================================================

def analyse_images_with_gemini(images, slide_title):

    if len(images) not in (1, 2):

        raise ValueError(
            "Only support 1 or 2 images."
        )

    contents = [
        build_prompt(
            len(images),
            slide_title
        )
    ]

    for img in images:

        contents.append(
            image_part(img)
        )

    response = client.models.generate_content(
    
        model=DEFAULT_MODEL,

        contents=contents,

        config=types.GenerateContentConfig(

            temperature=0.2,

            response_schema=SlideInsight,

            response_mime_type="application/json",

            max_output_tokens=3000,

        ),

    )

    candidate = response.candidates[0]

    print("Finish reason:", candidate.finish_reason)
    print(len(contents))
    if hasattr(candidate, "token_count"):
        print("Token:", candidate.token_count)

    print(response.text)

    parsed = response.parsed

    if parsed is None:
            print(response.text)
            raise RuntimeError("Gemini did not return valid structured output.")
   
    return sanitise_output(parsed)

# ==========================================================
# IMAGE
# ==========================================================

def replace_picture(shape, image_path):

    left = shape.left
    top = shape.top
    width = shape.width
    height = shape.height

    ratio = width / height

    cropped = crop_image(
        image_path,
        ratio,
    )

    slide = shape._parent

    picture = slide.shapes.add_picture(
        cropped,
        left,
        top,
        width,
        height,
    )

    parent = shape._element.getparent()

    old_index = parent.index(shape._element)

    parent.remove(picture._element)

    parent.insert(
        old_index,
        picture._element,
    )

    parent.remove(shape._element)


# ==========================================================
# TEXT
# ==========================================================

def fill_textboxes(slide, insight):

    boxes = textbox_shapes(slide)

    if len(boxes) < 3:

        raise RuntimeError(
            "Need at least 3 textboxes."
        )

    

    replace_text(
        boxes[1],
        insight.insight,
    )

    bullet = ""

    for p in insight.key_points:

        bullet += f"• {p}\n"

    replace_text(
        boxes[2],
        bullet.strip(),
    )


# ==========================================================
# 1 IMAGE
# ==========================================================

def fill_slide_one_image(
    slide,
    image_path,
):

    slide_title = get_slide_title(slide)

    insight = analyse_images_with_gemini(
        [image_path],
        slide_title,
    )

    pictures = picture_shapes(slide)

    if len(pictures) == 0:

        raise RuntimeError(
            "No picture placeholder."
        )

    replace_picture(
        pictures[0],
        image_path,
    )

    fill_textboxes(
        slide,
        insight,
    )


# ==========================================================
# 2 IMAGES
# ==========================================================

def fill_slide_two_images(
    slide,
    image1,
    image2,
):

    slide_title = get_slide_title(slide)

    insight = analyse_images_with_gemini(

        [
            image1,
            image2,
        ],

        slide_title,

    )

    pictures = picture_shapes(slide)

    if len(pictures) < 2:

        raise RuntimeError(
            "Need 2 picture placeholders."
        )

    pictures.sort(
        key=lambda x: x.left
    )

    replace_picture(
        pictures[0],
        image1,
    )

    replace_picture(
        pictures[1],
        image2,
    )

    fill_textboxes(
        slide,
        insight,
    )


# ==========================================================
# PROCESS
# ==========================================================

def process_slide(
    slide,
    images,
):

    if len(images) == 1:

        fill_slide_one_image(
            slide,
            images[0],
        )

    elif len(images) == 2:

        fill_slide_two_images(
            slide,
            images[0],
            images[1],
        )

    else:

        raise ValueError(
            "Only support 1 or 2 images."
        )

# ==========================================================
# MAIN
# ==========================================================

def create_report(
    folder_path,
    output_path="report.pptx",
    template_path=DEFAULT_TEMPLATE,
):

    images = list_images(folder_path)

    prs = Presentation(template_path)

    # remove slide 13 first
    # then remove slide 6
    remove_unused_slides(prs)

    if len(prs.slides) != 11:

        raise RuntimeError(
            f"Template should contain 11 slides after removing, got {len(prs.slides)}"
        )

    #
    # slide 1
    #
    # cover
    #

    image_index = 0

    #
    # slide 2
    #

    process_slide(

        prs.slides[1],

        [
            images[image_index],
        ],

    )

    image_index += 1

    #
    # slide 3
    #

    process_slide(

        prs.slides[2],

        [
            images[image_index],
        ],

    )

    image_index += 1

    #
    # slide 4
    #

    process_slide(

        prs.slides[3],

        [
            images[image_index],
        ],

    )

    image_index += 1

    #
    # slide 5
    #

    process_slide(

        prs.slides[4],

        [

            images[image_index],

            images[image_index + 1],

        ],

    )

    image_index += 2

    #
    # slide 6
    #

    process_slide(

        prs.slides[5],

        [
            images[image_index],
        ],

    )

    image_index += 1

    #
    # slide 7
    #

    process_slide(

        prs.slides[6],

        [
            images[image_index],
        ],

    )

    image_index += 1

    #
    # slide 8
    #

    process_slide(

        prs.slides[7],

        [
            images[image_index],
        ],

    )

    image_index += 1

    #
    # slide 9
    #

    process_slide(

        prs.slides[8],

        [
            images[image_index],
        ],

    )

    image_index += 1

    #
    # slide 10
    #

    process_slide(

        prs.slides[9],

        [
            images[image_index],
        ],

    )

    image_index += 1

    #
    # slide 11
    #

    process_slide(

        prs.slides[10],

        [
            images[image_index],
        ],

    )

    prs.save(folder_path + "/" +output_path)

    return folder_path