from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

def get_unread_count() -> int:
    """
    Spins up headless Chrome using an active profile.
    Visually scrapes badge numbers without interacting with messages.
    """
    options = Options()
    # Path to standard Chrome local data to maintain WhatsApp web login session
    options.add_argument(r"user-data-dir=C:\tmp\UltronChromeProfile") 
    options.add_argument("--headless=new")
    
    try:
        driver = webdriver.Chrome(options=options)
        driver.implicitly_wait(10)
        driver.get("https://web.whatsapp.com")
        
        # Scrape all span elements that denote unread badges
        # usually aria-label="Unread messages" or specific CSS classes in whatsapp web
        badge_xpath = "//span[contains(@aria-label, 'unread message')]"
        badges = driver.find_elements(By.XPATH, badge_xpath)
        
        count = 0
        for badge in badges:
            text = badge.text.strip()
            if text.isdigit():
                count += int(text)
                
        driver.quit()
        return count
    except Exception as e:
        print(f"[WHATSAPP SCRAPER ERROR] {e}")
        return -1
