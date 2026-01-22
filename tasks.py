from robocorp.tasks import task
from robocorp import browser
from RPA.Tables import Tables
from RPA.HTTP import HTTP
from RPA.PDF import PDF
import base64
from RPA.Archive import Archive
import time
import shutil

URL = "https://robotsparebinindustries.com"
CSV_URL = URL + "/orders.csv"
ROBOT_ORDER_TAB = "/#/robot-order"


@task
def order_robots_from_robot_spare_bin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    browser.configure(slowmo=100)
    download_csv_file()
    orders = get_orders()
    open_robot_spare_bin_website()
    skip_rights_modal()

    for i, order in enumerate(orders):
        fill_form(order)
        submit_order()
        extract_receipt(i)
        start_another_order()
        skip_rights_modal()

    zip_receipts()
    delete_receipts()


def download_csv_file():
    """
    Downloads the CSV file from the RobotSpareBin Industries Inc. website.
    """
    http = HTTP()
    http.download(CSV_URL, target_file="data/orders.csv", overwrite=True)


def get_orders():
    """
    Gets the orders from the CSV file.
    """
    tables = Tables()
    orders = tables.read_table_from_csv(
        "data/orders.csv", columns=["Order number", "Head", "Body", "Legs", "Address"]
    )
    return orders


def open_robot_spare_bin_website():
    """
    Opens the RobotSpareBin Industries Inc. website.
    """
    browser.goto(URL + ROBOT_ORDER_TAB)


def fill_form(order):
    """
    Fills the form with the order data.
    """
    page = browser.page()
    page.select_option("#head", str(order["Head"]))
    page.check("#id-body-" + str(order["Body"]))
    page.get_by_placeholder("Enter the part number for the legs").fill(
        str(order["Legs"])
    )
    page.fill("#address", order["Address"])
    return


def open_order_tab():
    """
    Opens the order tab.
    """
    page = browser.page()
    page.click("text=Order")
    return page.screenshot(full_page=True)


def skip_rights_modal():
    """
    Skips the rights modal.
    """
    page = browser.page()
    page.click("button.btn.btn-danger:has-text('I guess so...')")


def is_receipt_visible():
    """
    Checks if the receipt is visible on the page.
    Returns True if visible, False otherwise.
    """
    page = browser.page()
    try:
        receipt = page.locator("h3:has-text('Receipt')")
        receipt.wait_for(state="visible", timeout=1000)
        return True
    except Exception:
        return False


def submit_order():
    """
    Submits the order and retries until receipt is visible.
    """
    page = browser.page()

    while True:
        page.click("#order")
        if is_receipt_visible():
            break  # Receipt is visible, exit loop


def start_another_order():
    """
    Starts another order.
    """
    page = browser.page()
    page.click("#order-another")
    return


def add_image_to_receipt_html(receipt_html):
    """
    Takes a screenshot of the robot preview image and adds it to the receipt HTML.
    """
    page = browser.page()
    # Take screenshot of the robot preview image
    robot_preview_screenshot = page.locator("#robot-preview-image").screenshot()
    # Convert screenshot to base64
    screenshot_base64 = base64.b64encode(robot_preview_screenshot).decode("utf-8")
    # Create img tag with base64 data URI
    image_html = f'<div id="robot-preview-image"><img src="data:image/png;base64,{screenshot_base64}" alt="Robot Preview"></div>'
    # Combine receipt HTML with robot preview image
    combined_html = receipt_html + image_html
    return combined_html


def extract_receipt(order_number):
    """
    Extracts the receipt from the page.
    """
    page = browser.page()
    receipt_html = page.locator("#receipt").inner_html()
    # wait for preview to be plotted
    time.sleep(2)
    receipt_html_with_image = add_image_to_receipt_html(receipt_html)
    pdf = PDF()
    pdf.html_to_pdf(
        receipt_html_with_image, "output/receipts/receipt_" + str(order_number) + ".pdf"
    )
    return


def zip_receipts():
    """
    Zips the receipts.
    """
    zip = Archive()
    zip.archive_folder_with_zip(
        folder="output/receipts",
        archive_name="output/receipts.zip",
        include="*.pdf",
        recursive=True,
    )
    return


def delete_receipts():
    """
    Deletes the receipts.
    """
    shutil.rmtree("output/receipts")
    return