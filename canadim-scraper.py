#!/usr/bin/env python3
"""
Canadim Website Navbar Scraper
Downloads HTML content from all navbar links on canadim.com
"""

import requests
from bs4 import BeautifulSoup
import time
import os
from urllib.parse import urljoin, urlparse
import re
from pathlib import Path

class CandidimScraper:
    def __init__(self, base_url="https://www.canadim.com/", delay=2):
        self.base_url = base_url
        self.delay = delay  # Seconds between requests to be respectful
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.downloaded_urls = set()
        
        # Main navbar sections we want to focus on
        self.navbar_sections = [
            '/immigrate/',
            '/work/',
            '/study/',
            '/inadmissibility/',
            '/sponsorship/',
            '/business/',
            '/visitor-visas/',
            '/citizenship/',
            '/about-us/',
            '/contact-us/'
        ]
        
    def sanitize_filename(self, url):
        """Create a safe filename from a URL"""
        # Get the path part of the URL
        path = urlparse(url).path
        # Remove leading/trailing slashes and replace remaining slashes with underscores
        filename = path.strip('/').replace('/', '_')
        # Remove or replace invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        # Ensure it ends with .html
        if not filename.endswith('.html'):
            filename += '.html'
        # Handle empty filenames
        if filename == '.html' or filename == '':
            filename = 'index.html'
        return filename
    
    def get_page_content(self, url):
        """Fetch content from a URL with error handling"""
        try:
            print(f"Fetching: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def find_navbar_links(self, content, base_url):
        """Extract navbar links from page content"""
        soup = BeautifulSoup(content, 'html.parser')
        links = set()
        
        # Look for navigation elements
        nav_elements = soup.find_all(['nav', 'ul', 'div'], 
                                   class_=re.compile(r'nav|menu|header', re.I))
        
        # Also check for common navbar structures
        navbar_selectors = [
            'nav a',
            '.navbar a',
            '.nav a',
            '.menu a',
            '.navigation a',
            'header a',
            '.main-nav a',
            '.primary-nav a'
        ]
        
        # Find all potential navbar links
        all_links = soup.find_all('a', href=True)
        
        for link in all_links:
            href = link['href']
            full_url = urljoin(base_url, href)
            
            # Only include links that are part of canadim.com
            if 'canadim.com' in full_url:
                # Check if it's a navbar section or subsection
                path = urlparse(full_url).path
                if any(section in path for section in self.navbar_sections) or path in self.navbar_sections:
                    # Avoid unwanted file types and fragments
                    if not any(skip in full_url for skip in ['#', 'javascript:', 'mailto:', '.pdf', '.doc', '.jpg', '.png']):
                        links.add(full_url)
        
        return links
    
    def discover_all_navbar_links(self):
        """Discover all navbar links starting from the homepage"""
        all_links = set()
        pages_to_check = [self.base_url]
        checked_pages = set()
        
        print("Discovering navbar links from Canadim website...")
        
        # First, get links from the main page
        content = self.get_page_content(self.base_url)
        if content:
            main_links = self.find_navbar_links(content, self.base_url)
            all_links.update(main_links)
            
            # Add main section pages to check for sub-navigation
            for section in self.navbar_sections:
                section_url = urljoin(self.base_url, section)
                if section_url not in checked_pages:
                    pages_to_check.append(section_url)
        
        # Now check each main section for sub-navigation
        while pages_to_check and len(checked_pages) < 50:  # Limit to prevent infinite loops
            current_url = pages_to_check.pop(0)
            if current_url in checked_pages:
                continue
                
            checked_pages.add(current_url)
            content = self.get_page_content(current_url)
            
            if content:
                new_links = self.find_navbar_links(content, current_url)
                for link in new_links:
                    if link not in all_links:
                        all_links.add(link)
                        # Only add sub-pages if they're directly related to navbar sections
                        path = urlparse(link).path
                        if any(section in path for section in self.navbar_sections) and len(pages_to_check) < 20:
                            pages_to_check.append(link)
            
            time.sleep(self.delay)
        
        # Add some common pages that might not be in navbar but are important
        additional_pages = [
            'https://www.canadim.com/blog/',
            'https://www.canadim.com/news/',
            'https://www.canadim.com/faq/'
        ]
        
        for page in additional_pages:
            content = self.get_page_content(page)
            if content:  # Only add if page exists
                all_links.add(page)
        
        print(f"Discovered {len(all_links)} unique Canadim URLs")
        return sorted(list(all_links))
    
    def download_pages(self, urls, output_dir="canadim_pages"):
        """Download HTML content from all URLs"""
        # Create output directory
        Path(output_dir).mkdir(exist_ok=True)
        
        successful_downloads = 0
        failed_downloads = 0
        
        print(f"Starting download of {len(urls)} pages to '{output_dir}' directory...")
        
        for i, url in enumerate(urls, 1):
            if url in self.downloaded_urls:
                continue
                
            print(f"[{i}/{len(urls)}] Downloading: {url}")
            
            content = self.get_page_content(url)
            if content:
                filename = self.sanitize_filename(url)
                filepath = Path(output_dir) / filename
                
                # Handle duplicate filenames
                counter = 1
                original_filepath = filepath
                while filepath.exists():
                    name_part = original_filepath.stem
                    extension = original_filepath.suffix
                    filepath = original_filepath.parent / f"{name_part}_{counter}{extension}"
                    counter += 1
                
                try:
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(content)
                    print(f"  → Saved as: {filepath.name}")
                    self.downloaded_urls.add(url)
                    successful_downloads += 1
                except IOError as e:
                    print(f"  → Error saving {filepath}: {e}")
                    failed_downloads += 1
            else:
                failed_downloads += 1
            
            # Be respectful with delays
            time.sleep(self.delay)
        
        print(f"\nDownload complete!")
        print(f"Successfully downloaded: {successful_downloads} pages")
        print(f"Failed downloads: {failed_downloads} pages")
        print(f"Files saved in: {os.path.abspath(output_dir)}")
        
        return successful_downloads, failed_downloads

def main():
    print("Canadim Website Navbar Scraper")
    print("=" * 35)
    
    # Initialize scraper
    scraper = CandidimScraper(delay=2)  # 2 second delay to be respectful
    
    # Discover all navbar links
    navbar_urls = scraper.discover_all_navbar_links()
    
    if not navbar_urls:
        print("No navbar URLs found. Please check the website structure.")
        return
    
    # Show discovered URLs
    print(f"\nDiscovered URLs:")
    for i, url in enumerate(navbar_urls, 1):
        print(f"{i:3d}. {url}")
    
    # Ask user if they want to proceed
    response = input(f"\nProceed with downloading {len(navbar_urls)} pages? (y/N): ")
    if response.lower() != 'y':
        print("Download cancelled.")
        return
    
    # Download all pages
    scraper.download_pages(navbar_urls)

if __name__ == "__main__":
    main()
