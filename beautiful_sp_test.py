from bs4 import BeautifulSoup
import requests

# 1. Fetch the webpage
url = "https://www.geeksforgeeks.org/"
response = requests.get(url)

# 2. Parse the HTML content
soup = BeautifulSoup(response.text, 'html.parser')

# 3. Find and extract specific data (e.g., all paragraph tags)
paragraphs = soup.find_all('p')

for p in paragraphs:
    print(p.text)