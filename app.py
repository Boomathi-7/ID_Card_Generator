from flask import Flask, request, render_template, send_file
import io
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
import barcode
from barcode.writer import ImageWriter
import textwrap
from datetime import datetime

app = Flask(__name__)

import os

app = Flask(__name__)

@app.route("/")
def home():
    return "Hello, Render!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

FRONT_TEMPLATE_PATH = 'front_template.png'
BACK_TEMPLATE_PATH = 'back_template.png'
FONT_PATH = "arial.ttf"
LOGO_PATH = "college_logo.png"
AUTH_SIGNATURE_PATH = "auth_signature.png"
COLLEGE_CONTACT_NO = "0422 - 4419999"
COLLEGE_ADDRESS = [
    "KGiSL",
    "Institute of Technology",
    "KGiSL Campus, Thudiyalur Road,",
    "Saravanampatti,",
    "Coimbatore - 641 035"
] 

def center_x(card_width, element_width):
    return (card_width - element_width) // 2

def create_id_card_front(data, photo_file):
    card = Image.open(FRONT_TEMPLATE_PATH).convert("RGBA")
    card = card.resize((500, 750))
    draw = ImageDraw.Draw(card)
    card_width, card_height = card.size

    def get_text_size(draw, text, font):
        if hasattr(draw, "textbbox"): 
            bbox = draw.textbbox((0, 0), text, font=font)
            return bbox[2] - bbox[0], bbox[3] - bbox[1]
        else:  
            return draw.textsize(text, font=font)

    def draw_centered_text(draw, text, y, font, card_width, fill="black"):
        text_width, text_height = get_text_size(draw, text, font)
        x = (card_width - text_width) // 2
        draw.text((x, y), text, fill=fill, font=font)

    logo = Image.open(LOGO_PATH).convert("RGBA")
    logo = logo.resize((200, 130))
    logo_x = center_x(card_width, logo.width)
    card.paste(logo, (logo_x, 70), logo)

    student_photo = Image.open(photo_file).convert("RGBA")
    student_photo = student_photo.resize((220, 250))
    photo_x = center_x(card_width, student_photo.width)
    card.paste(student_photo, (photo_x, 250))

    try:
        font_large = ImageFont.truetype(FONT_PATH, 32)
        font_medium = ImageFont.truetype(FONT_PATH, 26)
    except IOError:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()

    draw_centered_text(draw, data['name'], 550, font_large, card_width)
    draw_centered_text(draw, data['rollno'], 590, font_medium, card_width)
    draw_centered_text(draw, data['department'], 630, font_medium, card_width)

    return card

def create_id_card_back(data, signature_file):
    card = Image.open(BACK_TEMPLATE_PATH).convert("RGBA")
    card = card.resize((500, 750))
    draw = ImageDraw.Draw(card)

    try:
        font_small = ImageFont.truetype(FONT_PATH, 18)
    except IOError:
        font_small = ImageFont.load_default()

    y_pos = 60

    valid_upto_str = data.get('validupto', 'N/A')
    try:
        valid_upto_date = datetime.strptime(valid_upto_str, '%Y-%m-%d')
    except (ValueError, KeyError):
        valid_upto_date = None

    if valid_upto_date:
        formatted_valid_upto = valid_upto_date.strftime('%d-%b-%Y')
    else:
        formatted_valid_upto = valid_upto_str

    draw.text((50, y_pos), f"Valid Upto: {formatted_valid_upto}", fill = 'black', font = font_small)
    y_pos += 30

    draw.text((50, y_pos), "Address", fill = "black", font = font_small)
    y_pos += 25
    address_lines = textwrap.wrap(data['address'], width = 40)
    for line in address_lines:
        draw.text((50, y_pos), line, fill = 'black', font = font_small)
        y_pos += 25

    draw.text((50, y_pos), f"Contact No: {data['contactno']}", fill = 'black', font = font_small)
    y_pos += 30

    draw.text((50, y_pos), "Student Signature : ", fill = 'black', font = font_small)
    student_sig = Image.open(signature_file).convert("RGBA")
    student_sig = student_sig.resize((120, 30))
    card.paste(student_sig, (230, y_pos), student_sig)
    y_pos += 30

    dob_format = data.get('dob', 'N/A')
    try:
        dob_date = datetime.strptime(dob_format, '%Y-%m-%d')
    except (ValueError, KeyError):
        dob_date = None

    if dob_date:
        formatted_dob = dob_date.strftime('%d/%m/%Y')
    else:
        formatted_dob = dob_format

    draw.text((50, y_pos), f"DOB: {formatted_dob}", fill = 'black', font = font_small)
    y_pos += 25

    draw.text((50, y_pos), f"Blood Group: {data['bloodgroup']}", fill = 'black', font = font_small)
    y_pos += 40

    auth_sig = Image.open(AUTH_SIGNATURE_PATH).convert("RGBA")
    auth_sig = auth_sig.resize((120, 60))
    card.paste(auth_sig, (50, y_pos), auth_sig)
    draw.text((50, y_pos + 70), "Authorized Signature", fill = 'black', font = font_small)
    y_pos += 100

    for line in COLLEGE_ADDRESS:
        draw.text((50, y_pos), line, fill = 'black', font = font_small)
        y_pos += 25

    draw.text((50, y_pos), f"Tel : {COLLEGE_CONTACT_NO}", fill = "black", font = font_small)

    

    try:
        rollno = data['rollno']
        code128 = barcode.get('code128', rollno, writer = ImageWriter())
        barcode_buffer = io.BytesIO()
        code128.write(barcode_buffer, options={'write_text' : False, 'module_height' : 15, 'text_distance' : 1})
        barcode_buffer.seek(0)

        barcode_img = Image.open(barcode_buffer).convert("RGBA")
        barcode_img = barcode_img.resize((300, 100))
        barcode_x = center_x(card.size[0], barcode_img.width)
        card.paste(barcode_img, (barcode_x, 600))


    except Exception as e:
        draw.text((350, 400), "Barcode Error", fill = 'red', font = font_small)

    return card

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods = ['POST'])
def generate_id_card():
    try:
        data = request.form
        photo_file = request.files['studentphoto']
        signature_file = request.files['studentsignature']

        front_image = create_id_card_front(data, photo_file)
        back_image = create_id_card_back(data, signature_file)

        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize = letter)

        img_buffer_front = io.BytesIO()
        front_image.save(img_buffer_front, format = 'PNG')
        img_buffer_front.seek(0)

        c.drawImage(ImageReader(img_buffer_front), 100, 250, width = 350, height = 500)
        c.showPage()

        img_buffer_back = io.BytesIO()
        back_image.save(img_buffer_back, format = 'PNG')
        img_buffer_back.seek(0)

        c.drawImage(ImageReader(img_buffer_back), 100, 250, width = 350, height = 500)

        c.save()
        buffer.seek(0)

        return send_file(buffer, as_attachment = True, download_name = "ID_Card.pdf", mimetype = 'application/pdf')

    except Exception as e:
        return f"An error occurred: {e}", 500

if __name__ == '__main__':
    app.run(debug = True)