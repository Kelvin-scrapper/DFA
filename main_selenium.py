import os
import time
import re
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import requests
from urllib.parse import urljoin, urlparse

class DFAMarketStatsDownloader:
    def __init__(self, download_path="./downloads"):
        self.base_url = "https://finansdanmark.dk"
        self.target_url = "https://finansdanmark.dk/tal-og-data/investeringsfondsstatistikker/statistikker-i-excel/"
        self.download_path = download_path
        self.driver = None
        
        # Create download directory if it doesn't exist
        os.makedirs(download_path, exist_ok=True)
    
    def setup_driver(self):
        """Setup Chrome driver with download preferences (regular Selenium)"""
        chrome_options = Options()
        
        # Set download preferences
        prefs = {
            "download.default_directory": os.path.abspath(self.download_path),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        # Chrome options for stability (headless mode)
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        
        # Disable automation flags
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Initialize WebDriver
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            # Execute script to remove automation flags
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        except Exception as e:
            print(f"Error setting up Chrome driver: {e}")
            print("Please ensure Chrome browser and ChromeDriver are installed")
            print("Download ChromeDriver from: https://chromedriver.chromium.org/")
            raise
        
        return self.driver
    
    def is_preliminary_file(self, filename):
        """Check if file is preliminary based on runbook requirements"""
        preliminary_keywords = ['foreloebig', 'foreløbig', 'preliminary']
        filename_lower = filename.lower()
        return any(keyword in filename_lower for keyword in preliminary_keywords)
    
    def is_final_file(self, filename):
        """Check if file is final version based on runbook requirements"""
        final_keywords = ['endelig', 'korrigeret', 'final']
        filename_lower = filename.lower()
        return any(keyword in filename_lower for keyword in final_keywords)
    
    def is_acceptable_file(self, filename):
        """Check if file is acceptable (final or without preliminary markers)"""
        filename_lower = filename.lower()
        
        # If it has final keywords, it's acceptable
        if self.is_final_file(filename):
            return True
        
        # If it doesn't have preliminary keywords, it's acceptable
        if not self.is_preliminary_file(filename):
            return True
        
        return False
    
    def extract_date_from_filename(self, filename):
        """Extract date from filename (e.g., 'Juli 2025' -> datetime object)"""
        # Danish month mapping
        danish_months = {
            'januar': 1, 'februar': 2, 'marts': 3, 'april': 4,
            'maj': 5, 'juni': 6, 'juli': 7, 'august': 8,
            'september': 9, 'oktober': 10, 'november': 11, 'december': 12
        }
        
        # Extract month and year from filename
        pattern = r'(\w+)\s+(\d{4})'
        match = re.search(pattern, filename.lower())
        
        if match:
            month_name, year = match.groups()
            if month_name in danish_months:
                return datetime(int(year), danish_months[month_name], 1)
        
        return None
    
    def validate_file_before_download(self, file_info):
        """Final validation before downloading - implements runbook requirements"""
        filename = file_info.get('title', '') + file_info.get('text', '') + file_info.get('url', '')
        
        print(f"\n--- Validating file: {file_info.get('title', 'Unknown')} ---")
        
        # Check 1: Must be Excel file
        if not filename.lower().endswith('.xlsx'):
            print("  ❌ Not an Excel file (.xlsx)")
            return False
        
        # Check 2: Must contain 'markedsstatistik'
        if 'markedsstatistik' not in filename.lower():
            print("  ❌ Not a Markedsstatistik file")
            return False
        
        # Check 3: Must not be preliminary (runbook requirement)
        if self.is_preliminary_file(filename):
            print("  ❌ File is preliminary (contains 'foreloebig') - SKIPPING as per runbook")
            return False
        
        # Check 4: Should be final or acceptable
        if not self.is_acceptable_file(filename):
            print("  ❌ File is not final or acceptable")
            return False
        
        # Check 5: Exclude other statistics types
        exclusion_terms = ['afkast', 'investor', 'kvartalsvis', 'quarterly']
        if any(term in filename.lower() for term in exclusion_terms):
            print(f"  ❌ File is not Markedsstatistik (ÅTD) - contains excluded terms")
            return False
        
        print("  ✅ File passed all validation checks")
        return True
    
    def process_markedsstatistik_link(self, link):
        """Process a single link to check if it's a valid Markedsstatistik file"""
        href = link.get_attribute("href") or ""
        title = link.get_attribute("title") or ""
        text = link.text or ""
        
        # Check if it's a Markedsstatistik file (not Afkaststatistik or Investorstatistik)
        combined_text = (href + " " + title + " " + text).lower()
        
        # Must contain markedsstatistik and be an Excel file
        if "markedsstatistik" not in combined_text:
            return None
            
        # Must be xlsx file
        if not (href.endswith('.xlsx') or '.xlsx' in combined_text):
            return None
        
        # Exclude other types of statistics
        exclusion_terms = ['afkast', 'investor', 'kvartalsvis', 'quarterly']
        if any(term in combined_text for term in exclusion_terms):
            return None
        
        print(f"Found potential Markedsstatistik file: {title or text}")
        
        # Check if it's preliminary (runbook requirement)
        if self.is_preliminary_file(combined_text):
            print(f"  ❌ SKIPPING preliminary file: {title or text}")
            return None
        
        # Check if it's final or acceptable
        is_final = self.is_final_file(combined_text)
        is_acceptable = self.is_acceptable_file(combined_text)
        
        if not (is_final or is_acceptable):
            print(f"  ❌ SKIPPING non-final file: {title or text}")
            return None
        
        print(f"  ✅ VALID file found: {title or text}")
        
        # Extract date and other info
        file_date = self.extract_date_from_filename(title or text)
        
        return {
            'url': href,
            'title': title,
            'text': text,
            'date': file_date,
            'is_final': is_final,
            'is_acceptable': is_acceptable
        }
    
    def filter_markedsstatistik_links(self, links):
        """Filter links to find only Markedsstatistik files"""
        markedsstatistik_links = []
        
        print(f"Checking {len(links)} total links on the page...")
        
        for i, link in enumerate(links):
            href = link.get_attribute("href") or ""
            title = link.get_attribute("title") or ""
            text = link.text or ""
            
            # Debug: print some links to see what we're finding
            if "markedsstatistik" in (href + title + text).lower():
                print(f"Link {i}: href='{href}', title='{title}', text='{text}'")
            
            link_info = self.process_markedsstatistik_link(link)
            if link_info:
                markedsstatistik_links.append(link_info)
        
        print(f"Found {len(markedsstatistik_links)} markedsstatistik links after filtering")
        return markedsstatistik_links
    
    def find_markedsstatistik_atd_links(self):
        """Find Markedsstatistik (ÅTD) download links specifically"""
        try:
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "a"))
            )
            
            print("Searching for Markedsstatistik (ÅTD) section...")
            
            # Look for all links directly
            all_links = self.driver.find_elements(By.TAG_NAME, "a")
            markedsstatistik_links = self.filter_markedsstatistik_links(all_links)
            
            return markedsstatistik_links
            
        except Exception as e:
            print(f"Error finding Markedsstatistik (ÅTD) links: {e}")
            return []
    
    def get_latest_files(self, links, num_files=1):
        """Get the latest final files based on runbook requirements"""
        # Filter for acceptable files only
        valid_links = []
        
        for link in links:
            if self.validate_file_before_download(link):
                valid_links.append(link)
        
        if not valid_links:
            print("No valid files found after validation!")
            return []
        
        # Sort by date (newest first)
        valid_links_with_dates = [link for link in valid_links if link['date']]
        valid_links_without_dates = [link for link in valid_links if not link['date']]
        
        # Sort dated files by date
        valid_links_with_dates.sort(key=lambda x: x['date'], reverse=True)
        
        # Combine: dated files first, then undated files
        sorted_links = valid_links_with_dates + valid_links_without_dates
        
        # Return the requested number of latest files
        return sorted_links[:num_files]
    
    def download_file(self, file_info):
        """Download a single file"""
        try:
            url = file_info['url']
            if not url.startswith('http'):
                url = urljoin(self.base_url, url)
            
            print(f"Downloading: {file_info['title']}")
            print(f"URL: {url}")
            
            # Use requests to download the file
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            # Extract filename from URL or use title
            filename = os.path.basename(urlparse(url).path)
            if not filename or not filename.endswith('.xlsx'):
                # Create filename from title if URL doesn't have proper filename
                safe_title = re.sub(r'[<>:"/\\|?*]', '_', file_info['title'])
                filename = f"{safe_title}.xlsx"
            
            filepath = os.path.join(self.download_path, filename)
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            print(f"Successfully downloaded: {filename}")
            return filepath
            
        except Exception as e:
            print(f"Error downloading {file_info['title']}: {e}")
            return None
    
    def run(self):
        """Main execution method"""
        try:
            print("Setting up Chrome driver...")
            self.setup_driver()
            
            print(f"Navigating to: {self.target_url}")
            self.driver.get(self.target_url)
            
            # Wait a bit for page to fully load
            time.sleep(3)
            
            print("Finding Markedsstatistik (ÅTD) download links...")
            links = self.find_markedsstatistik_atd_links()
            
            if not links:
                print("No Markedsstatistik (ÅTD) links found!")
                return
            
            print(f"Found {len(links)} potential Markedsstatistik (ÅTD) links")
            
            # Get latest file (just 1 file - the most recent)
            latest_files = self.get_latest_files(links, num_files=1)
            
            if not latest_files:
                print("No valid final (non-preliminary) Markedsstatistik files found!")
                return
            
            print(f"\nDownloading {len(latest_files)} latest Markedsstatistik file:")
            downloaded_files = []
            
            for file_info in latest_files:
                print(f"\n--- Processing file from {file_info['date'].strftime('%B %Y') if file_info['date'] else 'Unknown date'} ---")
                filepath = self.download_file(file_info)
                if filepath:
                    downloaded_files.append(filepath)
            
            print(f"\n=== Download Summary ===")
            print(f"Successfully downloaded {len(downloaded_files)} files:")
            for filepath in downloaded_files:
                print(f"  - {os.path.basename(filepath)}")
            
        except Exception as e:
            print(f"Error in main execution: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass  # Ignore cleanup errors

def main():
    """Main function to run the downloader"""
    downloader = DFAMarketStatsDownloader(download_path="./dfa_downloads")
    downloader.run()

if __name__ == "__main__":
    # Required packages installation check
    required_packages = [
        'selenium', 
        'requests'
    ]
    
    print("DFA Market Statistics Downloader (Regular Selenium)")
    print("=" * 50)
    print("\nRequired packages:")
    for package in required_packages:
        print(f"  - {package}")
    
    print("\nInstall with: pip install selenium requests")
    print("Make sure Chrome browser and ChromeDriver are installed!")
    print("\nStarting download process...\n")
    
    main()