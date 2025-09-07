# bot.py
import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageOps
import random
import string
import io
from datetime import datetime
import textwrap

# -------------------------------
# Config: replace token if you want to change later
# -------------------------------
DISCORD_TOKEN = "MTQxMzkwMDUxODY4MTc0MzM4MA.Gs-q6m.EykkmVMRv1k4_nM4pfrPib8gAPuBBfL7beFMyQ"
DEFAULT_TAX_RATE = 0.0  # used if user types skip or 0

# -------------------------------
# Discord Bot Setup
# -------------------------------
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# -------------------------------
# Helper functions
# -------------------------------
def generate_order_number(length=10):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def try_load_font(size=20, bold=False):
    # Try a few common font names/paths; fall back to default
    names = ["arialbd.ttf" if bold else "arial.ttf",
             "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except Exception:
            continue
    return ImageFont.load_default()

def format_money(v):
    return f"${v:,.2f}"

def create_receipt(store_name, products, product_images, tax_rate_percent=0.0):
    # products: list of (code, name, price, qty)
    tax_rate = tax_rate_percent / 100.0
    width = 900
    row_h = 120
    header_h = 140
    footer_h = 220
    height = header_h + max(len(products) * row_h, 1) + footer_h
    receipt = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(receipt)

    # fonts
    font_big = try_load_font(48, bold=True)
    font_med = try_load_font(22, bold=True)
    font_norm = try_load_font(20, bold=False)
    font_small = try_load_font(14, bold=False)

    # header
    draw.text((20, 12), "CLIENT COPY", font=font_small, fill='black')
    
    bbox = draw.textbbox((0, 0), store_name.upper(), font=font_big)
    w_text = bbox[2] - bbox[0]
    draw.text(((width - w_text) // 2, 20), store_name.upper(), font=font_big, fill='black')
    
    draw.text((width - 320, 28), datetime.now().strftime("%B %d %Y   %H:%M"), font=font_small, fill='black')

    # invoice and order number
    invoice_label = "*Invoice*"
    draw.text((20, 80), invoice_label, font=font_med, fill='black')
    order_num = generate_order_number(9)
    draw.text((160, 80), order_num, font=font_norm, fill='black')

    # draw a separator line
    draw.line([(20, 120), (width - 20, 120)], fill='black', width=1)

    # column headers
    start_y = 140
    draw.text((30, start_y), "QTY", font=font_med, fill='black')
    draw.text((90, start_y), "CODE", font=font_med, fill='black')
    draw.text((200, start_y), "DESCRIPTION", font=font_med, fill='black')
    draw.text((620, start_y), "UNIT PRICE", font=font_med, fill='black')
    draw.text((760, start_y), "TOTAL PRICE", font=font_med, fill='black')

    # product rows
    y = start_y + 28
    for i, (code, name, price, qty) in enumerate(products):
        # product image (if provided) on left side of the description
        img_x = 30
        img_y = y
        text_x = 200
        if product_images and i < len(product_images) and product_images[i]:
            try:
                img = Image.open(product_images[i]).convert("RGBA")
                thumb = ImageOps.contain(img, (100, 100))
                receipt.paste(thumb, (img_x, img_y), thumb if thumb.mode == "RGBA" else None)
            except Exception:
                pass  # if an image can't be opened, just skip it

        draw.text((30 + 120, y + 10), str(qty), font=font_norm, fill='black')  # QTY
        draw.text((90 + 120, y + 10), code, font=font_norm, fill='black')      # CODE
        draw.text((text_x, y + 10), name, font=font_norm, fill='black')        # DESCRIPTION
        draw.text((620, y + 10), format_money(price), font=font_norm, fill='black')  # UNIT
        draw.text((760, y + 10), format_money(price * qty), font=font_norm, fill='black')  # TOTAL

        # small thin line under each product
        draw.line([(20, y + 110), (width - 20, y + 110)], fill='#dddddd', width=1)
        y += row_h

    # totals area
    subtotal = sum([p[2] * p[3] for p in products])
    tax = subtotal * tax_rate
    total = subtotal + tax

    totals_x = 520
    totals_y = y + 20
    draw.text((totals_x, totals_y), "SUB-TOTAL", font=font_norm, fill='black')
    draw.text((totals_x + 200, totals_y), format_money(subtotal), font=font_norm, fill='black')
    draw.text((totals_x, totals_y + 30), "TAX", font=font_norm, fill='black')
    draw.text((totals_x + 200, totals_y + 30), format_money(tax), font=font_norm, fill='black')
    draw.text((totals_x, totals_y + 60), "RECEIPT TOTAL", font=font_med, fill='black')
    draw.text((totals_x + 200, totals_y + 60), format_money(total), font=font_med, fill='black')

    # bottom section with small return policy block
    footer_y = totals_y + 110
    draw.line([(20, footer_y - 10), (width - 20, footer_y - 10)], fill='black', width=1)
    policy = ("** Please retain as proof of purchase **\n\n"
              "Return Policy: Merchandise may be exchanged or returned for store credit within "
              "one (1) month of the original purchase date. Some items (personalized, watches, "
              "jewelry) may have different policies. See store for details.")
    # draw wrapped policy text
    wrapped = textwrap.fill(policy, width=110)
    draw.multiline_text((30, footer_y + 10), wrapped, font=font_small, fill='black', spacing=4)

    # order number again near footer
    draw.text((30, footer_y + 140), f"Order #: {order_num}", font=font_small, fill='black')

    # finalize
    output = io.BytesIO()
    receipt.save(output, format='PNG')
    output.seek(0)
    return output

# -------------------------------
# Discord Command
# -------------------------------
@bot.command()
async def receipt(ctx):
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel

    await ctx.send("Enter the **store name** (e.g., Louis Vuitton):")
    store_name_msg = await bot.wait_for('message', check=check)
    store_name = store_name_msg.content.strip()

    await ctx.send("How many products?")
    count_msg = await bot.wait_for('message', check=check)
    try:
        product_count = int(count_msg.content.strip())
        if product_count < 1:
            product_count = 1
    except Exception:
        product_count = 1

    products = []
    product_images = []

    for i in range(product_count):
        await ctx.send(f"Enter product {i+1} **name**:")
        name_msg = await bot.wait_for('message', check=check)
        name = name_msg.content.strip()

        await ctx.send(f"Enter product {i+1} **price** (numbers only):")
        price_msg = await bot.wait_for('message', check=check)
        try:
            price = float(price_msg.content.strip().replace(',', '').replace('$', ''))
        except Exception:
            price = 0.0

        await ctx.send(f"Upload an image for product {i+1} (attach file) or type `skip` to continue:")
        img_msg = await bot.wait_for('message', check=check)
        if img_msg.attachments:
            raw = await img_msg.attachments[0].read()
            product_images.append(io.BytesIO(raw))
        else:
            product_images.append(None)

        # generate a product code (like M80091)
        code = "M" + ''.join(random.choices(string.digits, k=5))
        qty = 1
        products.append((code, name, price, qty))

    await ctx.send("Enter tax rate as a percent (e.g., `13` for 13%). Type `0` for none:")
    tax_msg = await bot.wait_for('message', check=check)
    try:
        tax_rate = float(tax_msg.content.strip())
    except Exception:
        tax_rate = DEFAULT_TAX_RATE

    # Create receipt image
    try:
        img_bytes = create_receipt(store_name, products, product_images, tax_rate_percent=tax_rate)
        img_bytes.seek(0)
        discord_file = discord.File(fp=img_bytes, filename="receipt.png")
        await ctx.send("Here is your generated receipt (click to open and download):", file=discord_file)
    except Exception as e:
        await ctx.send(f"Failed to generate receipt. Error: {e}")

# -------------------------------
# Run Bot
# -------------------------------
bot.run(DISCORD_TOKEN)