import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import json
import re
import csv
import time
import argparse

class ShopAddressScraper:
    """
    A versatile shop address scraper that handles both static and dynamic websites
    """
    
    def __init__(self, url, dynamic=False, headless=True):
        """
        Initialize the scraper
        
        Args:
            url: The main URL of the shop/store locator
            dynamic: Boolean indicating if the site uses JavaScript
            headless: Run browser in headless mode (for Selenium)
        """
        self.url = url
        self.dynamic = dynamic
        self.headless = headless
        self.addresses = []
        
        if dynamic:
            self._setup_selenium()
    
    def _setup_selenium(self):
        """Setup Selenium WebDriver with Chrome"""
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        self.driver = webdriver.Chrome(options=chrome_options)
    
    def scrape_static_site(self):
        """
        Scrape addresses from static websites using requests + BeautifulSoup
        """
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        try:
            response = requests.get(self.url, headers=headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Strategy 1: Check for JSON-LD structured data
            json_ld_addresses = self._extract_json_ld(soup)
            if json_ld_addresses:
                self.addresses.extend(json_ld_addresses)
                return self.addresses
            
            # Strategy 2: Look for <address> tags
            address_tags = soup.find_all('address')
            if address_tags:
                for tag in address_tags:
                    address_text = tag.get_text(strip=True, separator=' ')
                    if address_text:
                        self.addresses.append({
                            'address': address_text,
                            'source': 'address_tag'
                        })
                return self.addresses
            
            # Strategy 3: Search for common address-related classes/ids
            address_patterns = [
                'address', 'location', 'store-address', 'shop-address',
                'contact-address', 'postal-address', 'business-address'
            ]
            
            for pattern in address_patterns:
                elements = soup.find_all(class_=re.compile(pattern, re.I))
                elements += soup.find_all(id=re.compile(pattern, re.I))
                
                for elem in elements:
                    address_text = elem.get_text(strip=True, separator=' ')
                    if address_text and len(address_text) > 10:
                        self.addresses.append({
                            'address': address_text,
                            'source': f'class/id: {pattern}'
                        })
            
            # Strategy 4: Regex pattern matching for addresses
            if not self.addresses:
                text = soup.get_text()
                regex_addresses = self._extract_by_regex(text)
                self.addresses.extend(regex_addresses)
            
            return self.addresses
            
        except Exception as e:
            print(f"Error scraping static site: {e}")
            return []
    
    def scrape_dynamic_site(self, wait_time=5):
        """
        Scrape addresses from dynamic websites using Selenium
        
        Args:
            wait_time: Time to wait for page to load (seconds)
        """
        try:
            self.driver.get(self.url)
            time.sleep(wait_time)  # Wait for JavaScript to load
            
            # Get the fully rendered HTML
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            
            # Try the same strategies as static scraping
            # Strategy 1: JSON-LD
            json_ld_addresses = self._extract_json_ld(soup)
            if json_ld_addresses:
                self.addresses.extend(json_ld_addresses)
            
            # Strategy 2: Address tags
            address_tags = soup.find_all('address')
            for tag in address_tags:
                address_text = tag.get_text(strip=True, separator=' ')
                if address_text:
                    self.addresses.append({
                        'address': address_text,
                        'source': 'address_tag'
                    })
            
            # Strategy 3: Common classes/IDs
            address_patterns = [
                'address', 'location', 'store-address', 'shop-address',
                'store-location', 'store-info', 'location-info'
            ]
            
            for pattern in address_patterns:
                elements = self.driver.find_elements(By.XPATH, 
                    f"//*[contains(@class, '{pattern}') or contains(@id, '{pattern}')]")
                
                for elem in elements:
                    address_text = elem.text.strip()
                    if address_text and len(address_text) > 10:
                        self.addresses.append({
                            'address': address_text,
                            'source': f'selenium: {pattern}'
                        })
            
            return self.addresses
            
        except Exception as e:
            print(f"Error scraping dynamic site: {e}")
            return []
        finally:
            if hasattr(self, 'driver'):
                self.driver.quit()
    
    def _extract_json_ld(self, soup):
        """Extract addresses from JSON-LD structured data"""
        addresses = []
        scripts = soup.find_all('script', type='application/ld+json')
        
        for script in scripts:
            try:
                data = json.loads(script.string)
                
                # Handle single object or array
                items = data if isinstance(data, list) else [data]
                
                for item in items:
                    if '@type' in item and item['@type'] in ['Organization', 'LocalBusiness', 'Store']:
                        if 'address' in item:
                            addr = item['address']
                            if isinstance(addr, dict):
                                full_address = self._format_structured_address(addr)
                                addresses.append({
                                    'address': full_address,
                                    'source': 'json-ld',
                                    'structured': addr
                                })
            except:
                continue
        
        return addresses
    
    def _format_structured_address(self, addr_dict):
        """Format structured address dictionary into string"""
        parts = []
        
        if 'streetAddress' in addr_dict:
            parts.append(addr_dict['streetAddress'])
        if 'addressLocality' in addr_dict:
            parts.append(addr_dict['addressLocality'])
        if 'addressRegion' in addr_dict:
            parts.append(addr_dict['addressRegion'])
        if 'postalCode' in addr_dict:
            parts.append(addr_dict['postalCode'])
        if 'addressCountry' in addr_dict:
            parts.append(addr_dict['addressCountry'])
        
        return ', '.join(parts)
    
    def _extract_by_regex(self, text):
        """Extract addresses using regex patterns"""
        addresses = []
        
        # Pattern for US addresses: number + street + city + state + zip
        us_pattern = r'\d+\s+[\w\s]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct|Circle|Cir|Way)[.,]?\s+[\w\s]+,\s+[A-Z]{2}\s+\d{5}'
        
        matches = re.findall(us_pattern, text, re.IGNORECASE)
        for match in matches:
            addresses.append({
                'address': match.strip(),
                'source': 'regex'
            })
        
        return addresses
    
    def scrape(self):
        """Main scraping method"""
        if self.dynamic:
            return self.scrape_dynamic_site()
        else:
            return self.scrape_static_site()
    
    def export_to_csv(self, filename='shop_addresses.csv'):
        """Export scraped addresses to CSV"""
        if not self.addresses:
            print("No addresses to export")
            return
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['address', 'source'])
            writer.writeheader()
            
            for addr in self.addresses:
                writer.writerow({
                    'address': addr['address'],
                    'source': addr['source']
                })
        
        print(f"Exported {len(self.addresses)} addresses to {filename}")
    
    def export_to_json(self, filename='shop_addresses.json'):
        """Export scraped addresses to JSON"""
        if not self.addresses:
            print("No addresses to export")
            return
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.addresses, f, indent=2, ensure_ascii=False)
        
        print(f"Exported {len(self.addresses)} addresses to {filename}")


# Example usage function
def main():
    parser = argparse.ArgumentParser(description='Scrape shop addresses from a URL')
    parser.add_argument('url', help='The URL to scrape')
    parser.add_argument('--dynamic', action='store_true', help='Use Selenium for dynamic sites')
    parser.add_argument('--output', default='shop_addresses.csv', help='Output filename')
    parser.add_argument('--format', choices=['csv', 'json'], default='csv', help='Output format')
    
    args = parser.parse_args()
    
    # Initialize scraper
    scraper = ShopAddressScraper(url=args.url, dynamic=args.dynamic)
    
    # Scrape addresses
    print(f"Scraping addresses from {args.url}...")
    addresses = scraper.scrape()
    
    # Display results
    print(f"\nFound {len(addresses)} addresses:")
    for i, addr in enumerate(addresses[:5], 1):  # Show first 5
        print(f"{i}. {addr['address'][:100]}... (source: {addr['source']})")
    
    # Export
    if args.format == 'csv':
        scraper.export_to_csv(args.output)
    else:
        scraper.export_to_json(args.output)


if __name__ == "__main__":
    main()
