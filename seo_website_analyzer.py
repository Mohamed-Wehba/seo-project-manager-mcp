#!/usr/bin/env python3
"""
SEO Website Analyzer MCP Server
محلل المواقع الإلكترونية المتقدم لمتخصصي السيو

Single file MCP server for comprehensive website SEO analysis
تحليل شامل للمواقع مع استخراج الكلمات المفتاحية ومصطلحات SEMrush
"""

import asyncio
import json
import logging
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse
from dataclasses import dataclass

import aiohttp
from bs4 import BeautifulSoup
import mcp.types as types
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions
import mcp.server.stdio

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seo-analyzer")

@dataclass
class SEOAnalysis:
    """Complete SEO analysis results"""
    url: str
    title: str
    business_type: str
    target_country: str
    target_language: str
    industry_category: str
    main_services: List[str]
    primary_keywords: List[str]
    secondary_keywords: List[str]
    competitor_terms: List[str]
    semrush_search_terms: List[str]
    technical_seo: Dict[str, Any]
    content_analysis: Dict[str, Any]
    meta_analysis: Dict[str, Any]

class SEOWebsiteAnalyzer:
    """Advanced SEO website analyzer"""
    
    def __init__(self):
        self.session = None
        
        # Industry keyword patterns for Arabic and English markets
        self.industry_patterns = {
            'ecommerce': [
                # English
                'shop', 'buy', 'cart', 'product', 'store', 'shopping', 'checkout', 'payment', 'ecommerce',
                # Arabic
                'متجر', 'شراء', 'منتج', 'تسوق', 'سلة', 'دفع', 'تجارة إلكترونية'
            ],
            'saas': [
                'software', 'platform', 'solution', 'dashboard', 'api', 'integration', 'subscription', 'saas',
                'برنامج', 'منصة', 'حل', 'لوحة تحكم', 'اشتراك', 'نظام'
            ],
            'consulting': [
                'consulting', 'consultant', 'advisory', 'expertise', 'strategy', 'solutions',
                'استشارة', 'استشاري', 'خبرة', 'استراتيجية', 'حلول'
            ],
            'healthcare': [
                'medical', 'health', 'doctor', 'clinic', 'hospital', 'treatment', 'care',
                'طبي', 'صحة', 'طبيب', 'عيادة', 'مستشفى', 'علاج', 'رعاية'
            ],
            'education': [
                'course', 'training', 'learn', 'education', 'school', 'university', 'study',
                'دورة', 'تدريب', 'تعلم', 'تعليم', 'مدرسة', 'جامعة', 'دراسة'
            ],
            'real_estate': [
                'property', 'real estate', 'homes', 'rent', 'buy', 'apartment', 'house',
                'عقار', 'عقارات', 'منزل', 'إيجار', 'شقة', 'فيلا'
            ],
            'finance': [
                'finance', 'bank', 'loan', 'investment', 'insurance', 'credit', 'money',
                'مال', 'بنك', 'قرض', 'استثمار', 'تأمين', 'ائتمان'
            ],
            'travel': [
                'travel', 'hotel', 'booking', 'vacation', 'tourism', 'flight', 'trip',
                'سفر', 'فندق', 'حجز', 'إجازة', 'سياحة', 'طيران', 'رحلة'
            ],
            'food': [
                'restaurant', 'food', 'delivery', 'menu', 'cuisine', 'dining', 'recipe',
                'مطعم', 'طعام', 'توصيل', 'قائمة', 'طبخ', 'وصفة'
            ],
            'technology': [
                'tech', 'software', 'development', 'digital', 'innovation', 'solution',
                'تقنية', 'تطوير', 'رقمي', 'ابتكار', 'حلول تقنية'
            ]
        }
        
        # Country indicators with Arabic support
        self.country_indicators = {
            'egypt': [
                '.eg', 'egypt', 'cairo', 'مصر', 'القاهرة', 'egp', 'egyptian', 
                'الإسكندرية', 'alexandria', 'جيزة', 'giza'
            ],
            'saudi': [
                '.sa', 'saudi', 'riyadh', 'السعودية', 'الرياض', 'sar', 'ksa',
                'جدة', 'jeddah', 'الدمام', 'dammam', 'مكة', 'مدينة'
            ],
            'uae': [
                '.ae', 'dubai', 'emirates', 'الإمارات', 'دبي', 'aed', 'uae',
                'أبوظبي', 'abu dhabi', 'الشارقة', 'sharjah'
            ],
            'kuwait': ['.kw', 'kuwait', 'الكويت', 'kwd', 'الكويتية'],
            'qatar': ['.qa', 'qatar', 'doha', 'قطر', 'الدوحة', 'qar'],
            'bahrain': ['.bh', 'bahrain', 'البحرين', 'المنامة', 'manama', 'bhd'],
            'lebanon': ['.lb', 'lebanon', 'beirut', 'لبنان', 'بيروت', 'lbp'],
            'jordan': ['.jo', 'jordan', 'amman', 'الأردن', 'عمان', 'jod'],
            'usa': ['.com', 'usa', 'america', 'usd', '$', 'united states'],
            'uk': ['.uk', '.co.uk', 'britain', 'london', 'gbp', '£'],
            'germany': ['.de', 'deutschland', 'berlin', 'eur', '€'],
            'france': ['.fr', 'france', 'paris', 'eur', '€']
        }

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def analyze_website(self, url: str) -> SEOAnalysis:
        """Complete website SEO analysis"""
        try:
            # Normalize URL
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url

            logger.info(f"Analyzing website: {url}")

            # Fetch website content
            html_content = await self._fetch_content(url)
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Extract all analysis components
            title = self._extract_title(soup)
            business_info = await self._analyze_business_type(soup, url)
            geo_info = self._analyze_geography(soup, url)
            keywords = self._extract_keywords(soup, url)
            technical = self._analyze_technical_seo(soup, url)
            content = self._analyze_content(soup)
            meta = self._analyze_meta_tags(soup)
            
            return SEOAnalysis(
                url=url,
                title=title,
                business_type=business_info['type'],
                target_country=geo_info['country'],
                target_language=geo_info['language'],
                industry_category=business_info['category'],
                main_services=business_info['services'],
                primary_keywords=keywords['primary'],
                secondary_keywords=keywords['secondary'],
                competitor_terms=keywords['competitor_terms'],
                semrush_search_terms=keywords['semrush_terms'],
                technical_seo=technical,
                content_analysis=content,
                meta_analysis=meta
            )
            
        except Exception as e:
            logger.error(f"Error analyzing website {url}: {str(e)}")
            raise

    async def _fetch_content(self, url: str) -> str:
        """Fetch website content with error handling"""
        try:
            async with self.session.get(url, allow_redirects=True) as response:
                if response.status == 200:
                    content = await response.text()
                    return content
                else:
                    raise Exception(f"HTTP {response.status}: {response.reason}")
        except Exception as e:
            logger.error(f"Error fetching {url}: {str(e)}")
            raise

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title"""
        title_tag = soup.find('title')
        return title_tag.get_text().strip() if title_tag else "No title found"

    async def _analyze_business_type(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Analyze business type and category with Arabic support"""
        text_content = soup.get_text().lower()
        
        # Determine industry category
        category_scores = {}
        for category, keywords in self.industry_patterns.items():
            score = sum(1 for keyword in keywords if keyword.lower() in text_content)
            if score > 0:
                category_scores[category] = score
        
        primary_category = max(category_scores.items(), key=lambda x: x[1])[0] if category_scores else 'general'
        
        # Extract services/products
        services = self._extract_services(soup)
        
        # Determine business type
        business_type = self._determine_business_type(soup, url)
        
        return {
            'type': business_type,
            'category': primary_category,
            'services': services[:15]
        }

    def _extract_services(self, soup: BeautifulSoup) -> List[str]:
        """Extract main services/products from website"""
        services = set()
        
        service_selectors = [
            'nav a', '.menu a', '.navbar a', '.navigation a',
            '.services', '.products', '.solutions',
            'h1', 'h2', 'h3', 'h4',
            '.service-title', '.product-title',
            '.card-title', '.item-title',
            '[class*="service"]', '[class*="product"]'
        ]
        
        for selector in service_selectors:
            try:
                elements = soup.select(selector)
                for element in elements:
                    text = element.get_text().strip()
                    if 2 < len(text) < 100 and not text.isdigit():
                        exclude_words = ['home', 'about', 'contact', 'blog', 'news', 'الرئيسية', 'من نحن', 'اتصل بنا']
                        if not any(word in text.lower() for word in exclude_words):
                            services.add(text)
            except Exception:
                continue
        
        return list(services)

    def _determine_business_type(self, soup: BeautifulSoup, url: str) -> str:
        """Determine specific business type with Arabic support"""
        text = soup.get_text().lower()
        
        business_indicators = {
            'E-commerce': ['shop', 'buy', 'cart', 'ecommerce', 'متجر', 'شراء', 'سلة', 'تسوق'],
            'SaaS': ['saas', 'software', 'platform', 'برنامج', 'منصة', 'نظام'],
            'Content/Blog': ['blog', 'article', 'news', 'مدونة', 'مقال', 'أخبار'],
            'Service Business': ['service', 'consulting', 'agency', 'خدمة', 'استشارة', 'وكالة'],
            'Portfolio': ['portfolio', 'work', 'project', 'معرض أعمال', 'مشروع'],
            'Healthcare': ['medical', 'health', 'clinic', 'طبي', 'صحة', 'عيادة'],
            'Education': ['education', 'course', 'training', 'تعليم', 'دورة', 'تدريب']
        }
        
        for business_type, indicators in business_indicators.items():
            if any(indicator in text for indicator in indicators):
                return business_type
                
        return 'Corporate Website'

    def _analyze_geography(self, soup: BeautifulSoup, url: str) -> Dict[str, str]:
        """Analyze target geography and language with Arabic support"""
        text_content = soup.get_text().lower()
        
        # Detect country
        detected_country = 'international'
        country_scores = {}
        
        for country, indicators in self.country_indicators.items():
            score = sum(1 for indicator in indicators if indicator.lower() in url.lower() or indicator.lower() in text_content)
            if score > 0:
                country_scores[country] = score
        
        if country_scores:
            detected_country = max(country_scores.items(), key=lambda x: x[1])[0]
        
        # Detect language
        html_tag = soup.find('html')
        lang_attr = html_tag.get('lang') if html_tag else None
        
        if lang_attr:
            language = lang_attr[:2]
        elif self._contains_arabic(text_content):
            language = 'ar'
        else:
            language = 'en'
        
        return {
            'country': detected_country,
            'language': language
        }

    def _contains_arabic(self, text: str) -> bool:
        """Check if text contains Arabic characters"""
        arabic_chars = set('أبتثجحخدذرزسشصضطظعغفقكلمنهويةى')
        return any(char in arabic_chars for char in text)

    def _extract_keywords(self, soup: BeautifulSoup, url: str) -> Dict[str, List[str]]:
        """Extract and categorize keywords with Arabic support"""
        # Extract from important elements
        title = soup.find('title')
        h1_tags = soup.find_all('h1')
        h2_tags = soup.find_all('h2')
        h3_tags = soup.find_all('h3')
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        
        # Primary keywords (from titles and H1s)
        primary_keywords = []
        if title:
            primary_keywords.extend(self._extract_phrases(title.get_text()))
        for h1 in h1_tags:
            primary_keywords.extend(self._extract_phrases(h1.get_text()))
        
        # Secondary keywords (from H2s, H3s and meta)
        secondary_keywords = []
        for h2 in h2_tags:
            secondary_keywords.extend(self._extract_phrases(h2.get_text()))
        for h3 in h3_tags[:5]:
            secondary_keywords.extend(self._extract_phrases(h3.get_text()))
        if meta_desc:
            secondary_keywords.extend(self._extract_phrases(meta_desc.get('content', '')))
        if meta_keywords:
            keywords_list = [kw.strip() for kw in meta_keywords.get('content', '').split(',')]
            secondary_keywords.extend(keywords_list)
        
        # Clean and deduplicate
        primary_keywords = list(set([kw for kw in primary_keywords if len(kw) > 2]))[:20]
        secondary_keywords = list(set([kw for kw in secondary_keywords if len(kw) > 2 and kw not in primary_keywords]))[:25]
        
        # Generate SEMrush search terms
        semrush_terms = self._generate_semrush_terms(primary_keywords, secondary_keywords)
        
        # Generate competitor analysis terms
        competitor_terms = self._generate_competitor_terms(primary_keywords)
        
        return {
            'primary': primary_keywords,
            'secondary': secondary_keywords,
            'semrush_terms': semrush_terms,
            'competitor_terms': competitor_terms
        }

    def _extract_phrases(self, text: str) -> List[str]:
        """Extract meaningful phrases from text (Arabic and English)"""
        if not text:
            return []
        
        # Clean text but preserve Arabic characters
        text = re.sub(r'[^\w\s\u0600-\u06FF\u0750-\u077F]', ' ', text)
        words = text.lower().split()
        
        phrases = []
        
        # Single words
        for word in words:
            if (len(word) >= 3) or (len(word) >= 2 and self._contains_arabic(word)):
                phrases.append(word)
        
        # Two-word phrases
        for i in range(len(words) - 1):
            word1, word2 = words[i], words[i+1]
            if ((len(word1) >= 3 and len(word2) >= 3) or 
                (len(word1) >= 2 and len(word2) >= 2 and 
                 (self._contains_arabic(word1) or self._contains_arabic(word2)))):
                phrases.append(f"{word1} {word2}")
        
        # Three-word phrases (selective)
        for i in range(len(words) - 2):
            word1, word2, word3 = words[i], words[i+1], words[i+2]
            if all(len(word) >= 2 for word in [word1, word2, word3]):
                phrase = f"{word1} {word2} {word3}"
                if len(phrase) <= 50:
                    phrases.append(phrase)
        
        return phrases

    def _generate_semrush_terms(self, primary: List[str], secondary: List[str]) -> List[str]:
        """Generate SEMrush search terms with Arabic support"""
        semrush_terms = []
        
        # Core business terms
        for term in primary[:8]:
            if len(term) > 1:
                if not self._contains_arabic(term):
                    semrush_terms.extend([
                        term,
                        f"{term} competitors",
                        f"{term} alternative",
                        f"best {term}",
                        f"{term} review"
                    ])
                else:
                    semrush_terms.extend([
                        term,
                        f"منافسين {term}",
                        f"بديل {term}",
                        f"أفضل {term}",
                        f"مراجعة {term}"
                    ])
        
        # Service-based terms
        for term in secondary[:5]:
            if len(term) > 1:
                if not self._contains_arabic(term):
                    semrush_terms.extend([
                        f"{term} service",
                        f"{term} company",
                        f"{term} provider"
                    ])
                else:
                    semrush_terms.extend([
                        f"خدمة {term}",
                        f"شركة {term}",
                        f"مقدم {term}"
                    ])
        
        return list(set(semrush_terms))[:30]

    def _generate_competitor_terms(self, primary_keywords: List[str]) -> List[str]:
        """Generate competitor analysis terms with Arabic support"""
        competitor_terms = []
        
        for keyword in primary_keywords[:8]:
            if len(keyword) > 1:
                if not self._contains_arabic(keyword):
                    competitor_terms.extend([
                        f"{keyword} competitors",
                        f"{keyword} vs",
                        f"alternative to {keyword}",
                        f"similar to {keyword}",
                        f"{keyword} comparison",
                        f"top {keyword} companies"
                    ])
                else:
                    competitor_terms.extend([
                        f"منافسين {keyword}",
                        f"{keyword} مقابل",
                        f"بديل {keyword}",
                        f"مشابه {keyword}",
                        f"مقارنة {keyword}",
                        f"أفضل شركات {keyword}"
                    ])
        
        return list(set(competitor_terms))[:20]

    def _analyze_technical_seo(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Analyze technical SEO factors"""
        technical = {
            'has_ssl': url.startswith('https://'),
            'title_length': len(soup.find('title').get_text() if soup.find('title') else ''),
            'meta_description': None,
            'h1_count': len(soup.find_all('h1')),
            'h2_count': len(soup.find_all('h2')),
            'h3_count': len(soup.find_all('h3')),
            'internal_links': len([a for a in soup.find_all('a', href=True) 
                                  if a['href'] and not a['href'].startswith(('http', 'mailto:', 'tel:'))]),
            'external_links': len([a for a in soup.find_all('a', href=True) 
                                  if a['href'] and a['href'].startswith('http') and urlparse(url).netloc not in a['href']]),
            'images': len(soup.find_all('img')),
            'alt_text_missing': len([img for img in soup.find_all('img') if not img.get('alt')]),
            'schema_markup': len(soup.find_all('script', type='application/ld+json')),
            'canonical_tag': bool(soup.find('link', rel='canonical')),
            'robots_meta': bool(soup.find('meta', attrs={'name': 'robots'})),
            'viewport_meta': bool(soup.find('meta', attrs={'name': 'viewport'})),
            'lang_attribute': bool(soup.find('html', lang=True)),
            'structured_data': self._analyze_structured_data(soup)
        }
        
        # Meta description analysis
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            content = meta_desc.get('content', '')
            technical['meta_description'] = {
                'exists': True,
                'length': len(content),
                'content': content[:160] + '...' if len(content) > 160 else content
            }
        else:
            technical['meta_description'] = {'exists': False, 'length': 0, 'content': ''}
        
        return technical

    def _analyze_structured_data(self, soup: BeautifulSoup) -> Dict[str, int]:
        """Analyze structured data types"""
        structured_data = {
            'json_ld': len(soup.find_all('script', type='application/ld+json')),
            'microdata': len(soup.find_all(attrs={'itemscope': True})),
            'rdfa': len(soup.find_all(attrs={'typeof': True})),
            'open_graph': len(soup.find_all('meta', attrs={'property': lambda x: x and x.startswith('og:')})),
            'twitter_cards': len(soup.find_all('meta', attrs={'name': lambda x: x and x.startswith('twitter:')}))
        }
        return structured_data

    def _analyze_content(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Analyze content quality with Arabic support"""
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
            
        text_content = soup.get_text()
        paragraphs = soup.find_all('p')
        
        # Word count (handle Arabic text)
        words = text_content.split()
        word_count = len(words)
        
        # Reading ease (works better with English)
        reading_ease = 0
        try:
            if not self._contains_arabic(text_content):
                # Simple reading ease calculation for English
                sentences = len([s for s in text_content.split('.') if s.strip()])
                if sentences > 0:
                    avg_sentence_length = word_count / sentences
                    reading_ease = 206.835 - 1.015 * avg_sentence_length
        except:
            reading_ease = 0
        
        return {
            'word_count': word_count,
            'paragraph_count': len(paragraphs),
            'reading_ease': reading_ease,
            'avg_words_per_paragraph': word_count / len(paragraphs) if paragraphs else 0,
            'headings_structure': {
                'h1': len(soup.find_all('h1')),
                'h2': len(soup.find_all('h2')),
                'h3': len(soup.find_all('h3')),
                'h4': len(soup.find_all('h4')),
                'h5': len(soup.find_all('h5')),
                'h6': len(soup.find_all('h6'))
            },
            'has_arabic_content': self._contains_arabic(text_content),
            'content_language': 'ar' if self._contains_arabic(text_content) else 'en'
        }

    def _analyze_meta_tags(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Analyze meta tags comprehensively"""
        meta_tags = {}
        
        # Standard meta tags
        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property') or meta.get('http-equiv')
            content = meta.get('content')
            if name and content:
                meta_tags[name] = content
        
        # Analyze important meta tags
        analysis = {
            'total_count': len(meta_tags),
            'has_description': 'description' in meta_tags,
            'has_keywords': 'keywords' in meta_tags,
            'has_robots': 'robots' in meta_tags,
            'has_viewport': 'viewport' in meta_tags,
            'has_charset': bool(soup.find('meta', charset=True)),
            'open_graph_tags': len([k for k in meta_tags.keys() if k.startswith('og:')]),
            'twitter_tags': len([k for k in meta_tags.keys() if k.startswith('twitter:')]),
            'all_tags': meta_tags
        }
        
        return analysis

# MCP Server Implementation
server = Server("seo-website-analyzer")

def format_seo_report(analysis: SEOAnalysis) -> str:
    """Format comprehensive SEO analysis report"""
    
    report = f"""
# تقرير تحليل الموقع الإلكتروني - SEO Website Analysis Report
**الرابط - URL:** {analysis.url}
**العنوان - Title:** {analysis.title}

## معلومات العمل - Business Intelligence
- **نوع العمل - Business Type:** {analysis.business_type}
- **فئة الصناعة - Industry Category:** {analysis.industry_category}  
- **الدولة المستهدفة - Target Country:** {analysis.target_country}
- **اللغة - Language:** {analysis.target_language}

## الخدمات والمنتجات الرئيسية - Main Services/Products
{chr(10).join(f"• {service}" for service in analysis.main_services[:12])}

## الكلمات المفتاحية الأساسية - Primary Keywords
{chr(10).join(f"• {keyword}" for keyword in analysis.primary_keywords[:15])}

## الكلمات المفتاحية الثانوية - Secondary Keywords  
{chr(10).join(f"• {keyword}" for keyword in analysis.secondary_keywords[:20])}

## مصطلحات البحث في SEMrush - SEMrush Search Terms
{chr(10).join(f"• {term}" for term in analysis.semrush_search_terms[:20])}

## مصطلحات تحليل المنافسين - Competitor Analysis Terms
{chr(10).join(f"• {term}" for term in analysis.competitor_terms[:15])}

## التحليل التقني للسيو - Technical SEO Analysis
- **شهادة الأمان SSL:** {'✅ متوفر' if analysis.technical_seo['has_ssl'] else '❌ غير متوفر'}
- **طول العنوان - Title Length:** {analysis.technical_seo['title_length']} حرف
- **الوصف التعريفي - Meta Description:** {'✅ متوفر' if analysis.technical_seo['meta_description']['exists'] else '❌ مفقود'} ({analysis.technical_seo['meta_description']['length']} حرف)
- **عناوين H1:** {analysis.technical_seo['h1_count']} 
- **عناوين H2:** {analysis.technical_seo['h2_count']}
- **عناوين H3:** {analysis.technical_seo['h3_count']}
- **الروابط الداخلية - Internal Links:** {analysis.technical_seo['internal_links']}
- **الروابط الخارجية - External Links:** {analysis.technical_seo['external_links']}
- **عدد الصور - Images:** {analysis.technical_seo['images']}
- **صور بدون Alt Text:** {analysis.technical_seo['alt_text_missing']} 
- **Schema Markup:** {analysis.technical_seo['schema_markup']} instances
- **Canonical Tag:** {'✅' if analysis.technical_seo['canonical_tag'] else '❌'}
- **Robots Meta:** {'✅' if analysis.technical_seo['robots_meta'] else '❌'}
- **Viewport Meta:** {'✅' if analysis.technical_seo['viewport_meta'] else '❌'}
- **Lang Attribute:** {'✅' if analysis.technical_seo['lang_attribute'] else '❌'}

### البيانات المنظمة - Structured Data
- **JSON-LD:** {analysis.technical_seo['structured_data']['json_ld']}
- **Open Graph:** {analysis.technical_seo['structured_data']['open_graph']} 
- **Twitter Cards:** {analysis.technical_seo['structured_data']['twitter_cards']}
- **Microdata:** {analysis.technical_seo['structured_data']['microdata']}

## تحليل المحتوى - Content Analysis  
- **عدد الكلمات - Word Count:** {analysis.content_analysis['word_count']} كلمة
- **عدد الفقرات - Paragraphs:** {analysis.content_analysis['paragraph_count']}
- **متوسط الكلمات لكل فقرة:** {analysis.content_analysis['avg_words_per_paragraph']:.1f}
- **نقاط سهولة القراءة:** {analysis.content_analysis['reading_ease']:.1f}
- **يحتوي على محتوى عربي:** {'نعم' if analysis.content_analysis['has_arabic_content'] else 'لا'}
- **لغة المحتوى الأساسية:** {analysis.content_analysis['content_language']}

### هيكل العناوين - Headings Structure
- **H1:** {analysis.content_analysis['headings_structure']['h1']}
- **H2:** {analysis.content_analysis['headings_structure']['h2']}  
- **H3:** {analysis.content_analysis['headings_structure']['h3']}
- **H4:** {analysis.content_analysis['headings_structure']['h4']}
- **H5:** {analysis.content_analysis['headings_structure']['h5']}
- **H6:** {analysis.content_analysis['headings_structure']['h6']}

## تحليل الـ Meta Tags
- **إجمالي Meta Tags:** {analysis.meta_analysis['total_count']}
- **Meta Description:** {'✅' if analysis.meta_analysis['has_description'] else '❌'}
- **Meta Keywords:** {'✅' if analysis.meta_analysis['has_keywords'] else '❌'}
- **Meta Robots:** {'✅' if analysis.meta_analysis['has_robots'] else '❌'}
- **Viewport:** {'✅' if analysis.meta_analysis['has_viewport'] else '❌'}
- **Charset:** {'✅' if analysis.meta_analysis['has_charset'] else '❌'}
- **Open Graph Tags:** {analysis.meta_analysis['open_graph_tags']}
- **Twitter Tags:** {analysis.meta_analysis['twitter_tags']}

## التوصيات والإجراءات المطلوبة - Recommended Actions

### 1. البحث عن الكلمات المفتاحية - Keyword Research
- استخدم مصطلحات SEMrush المذكورة أعلاه في أدوات البحث
- قم بتحليل حجم البحث والمنافسة لكل كلمة مفتاحية
- ركز على الكلمات الأساسية في استراتيجية المحتوى

### 2. تحليل المنافسين - Competitor Analysis  
- استخدم مصطلحات تحليل المنافسين في SEMrush
- قم بدراسة المواقع المنافسة للكلمات المفتاحية الأساسية
- حدد الفجوات في الكلمات المفتاحية والمحتوى

### 3. التحسينات التقنية - Technical Improvements
{_get_technical_recommendations(analysis.technical_seo)}

### 4. تحسين المحتوى - Content Optimization
{_get_content_recommendations(analysis)}

### 5. استراتيجية SEMrush
**لاستخدام المصطلحات في SEMrush:**
1. **Organic Research:** أدخل المصطلحات لإيجاد المنافسين
2. **Keyword Magic Tool:** استخدمها كبذور لاكتشاف كلمات جديدة  
3. **Position Tracking:** تتبع ترتيبك للكلمات المفتاحية
4. **Keyword Gap:** مقارنة موقعك مع المنافسين
5. **Content Gap:** إيجاد فرص المحتوى الجديدة

---
**النتيجة الإجمالية - Overall Score:** {_calculate_seo_score(analysis.technical_seo)}/100

*تم إنشاء هذا التقرير بواسطة SEO Website Analyzer - MCP Server*
    """
    
    return report

def _get_technical_recommendations(technical_seo: dict) -> str:
    """Generate technical SEO recommendations"""
    recommendations = []
    
    if not technical_seo['has_ssl']:
        recommendations.append("• قم بتفعيل شهادة SSL للموقع")
    
    if not technical_seo['meta_description']['exists']:
        recommendations.append("• أضف Meta Description للصفحات")
    elif technical_seo['meta_description']['length'] < 120:
        recommendations.append("• قم بتحسين طول Meta Description (120-160 حرف)")
    elif technical_seo['meta_description']['length'] > 160:
        recommendations.append("• قم بتقصير Meta Description (أقل من 160 حرف)")
    
    if technical_seo['title_length'] > 60:
        recommendations.append("• قم بتقصير عنوان الصفحة (أقل من 60 حرف)")
    elif technical_seo['title_length'] < 30:
        recommendations.append("• قم بتوسيع عنوان الصفحة (30-60 حرف)")
    
    if technical_seo['h1_count'] == 0:
        recommendations.append("• أضف عنوان H1 للصفحة")
    elif technical_seo['h1_count'] > 1:
        recommendations.append("• استخدم عنوان H1 واحد فقط للصفحة")
    
    if not technical_seo['canonical_tag']:
        recommendations.append("• أضف Canonical Tag للصفحات")
    
    if not technical_seo['robots_meta']:
        recommendations.append("• أضف Meta Robots للتحكم في الفهرسة")
    
    if not technical_seo['viewport_meta']:
        recommendations.append("• أضف Viewport Meta Tag للجوال")
    
    if not technical_seo['lang_attribute']:
        recommendations.append("• أضف Lang Attribute لعنصر HTML")
    
    if technical_seo['alt_text_missing'] > 0:
        recommendations.append(f"• أضف Alt Text لـ {technical_seo['alt_text_missing']} صورة")
    
    if technical_seo['schema_markup'] == 0:
        recommendations.append("• أضف Schema Markup للبيانات المنظمة")
    
    return '\n'.join(recommendations) if recommendations else "• الموقع جيد تقنياً! ✅"

def _get_content_recommendations(analysis: SEOAnalysis) -> str:
    """Generate content optimization recommendations"""
    recommendations = []
    content = analysis.content_analysis
    
    if content['word_count'] < 300:
        recommendations.append("• قم بزيادة محتوى الصفحة (300+ كلمة)")
    
    if content['paragraph_count'] < 3:
        recommendations.append("• قم بتقسيم المحتوى لفقرات أكثر")
    
    if content['avg_words_per_paragraph'] > 150:
        recommendations.append("• قم بتقسيم الفقرات الطويلة لسهولة القراءة")
    
    if content['headings_structure']['h2'] < 2:
        recommendations.append("• استخدم عناوين H2 لتنظيم المحتوى")
    
    if content['reading_ease'] < 60 and content['reading_ease'] > 0:
        recommendations.append("• حسّن من سهولة قراءة النص")
    
    if len(analysis.primary_keywords) < 3:
        recommendations.append("• ركز على المزيد من الكلمات المفتاحية الأساسية")
    
    return '\n'.join(recommendations) if recommendations else "• المحتوى منظم بشكل جيد! ✅"

def _calculate_seo_score(technical_seo: dict) -> int:
    """Calculate overall SEO score"""
    score = 0
    
    # SSL Certificate (10 points)
    if technical_seo['has_ssl']:
        score += 10
    
    # Meta Description (15 points)
    if technical_seo['meta_description']['exists']:
        score += 10
        if 120 <= technical_seo['meta_description']['length'] <= 160:
            score += 5
    
    # Title optimization (10 points)
    if 30 <= technical_seo['title_length'] <= 60:
        score += 10
    elif technical_seo['title_length'] > 0:
        score += 5
    
    # H1 structure (15 points)
    if technical_seo['h1_count'] == 1:
        score += 15
    elif technical_seo['h1_count'] > 0:
        score += 5
    
    # Alt text (10 points)
    if technical_seo['images'] > 0:
        alt_ratio = (technical_seo['images'] - technical_seo['alt_text_missing']) / technical_seo['images']
        score += int(alt_ratio * 10)
    else:
        score += 5
    
    # Schema markup (10 points)
    if technical_seo['schema_markup'] > 0:
        score += 10
    
    # Canonical tag (10 points)
    if technical_seo['canonical_tag']:
        score += 10
    
    # Viewport meta (10 points)
    if technical_seo['viewport_meta']:
        score += 10
    
    # Lang attribute (5 points)
    if technical_seo['lang_attribute']:
        score += 5
    
    # Robots meta (5 points)
    if technical_seo['robots_meta']:
        score += 5
    
    return min(score, 100)

@server.list_tools()
async def handle_list_tools() -> List[types.Tool]:
    """List available SEO analysis tools"""
    return [
        types.Tool(
            name="analyze_website",
            description="تحليل شامل لأي موقع إلكتروني - Complete SEO analysis of any website. Extracts business info, keywords, technical SEO data, and generates SEMrush search terms.",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "رابط الموقع المراد تحليله - Website URL to analyze (with or without https://)"
                    }
                },
                "required": ["url"]
            }
        ),
        types.Tool(
            name="extract_semrush_terms",
            description="استخراج مصطلحات SEMrush للبحث - Generate SEMrush search terms based on website analysis for keyword research and competitor analysis",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string", 
                        "description": "رابط الموقع - Website URL to generate SEMrush terms for"
                    }
                },
                "required": ["url"]
            }
        ),
        types.Tool(
            name="competitor_analysis_terms",
            description="مصطلحات تحليل المنافسين - Generate competitor analysis search terms for finding and analyzing competing websites",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "رابط الموقع لتحليل منافسيه - Website URL for competitor analysis"
                    }
                },
                "required": ["url"]
            }
        ),
        types.Tool(
            name="technical_seo_audit",
            description="مراجعة تقنية شاملة للسيو - Focused technical SEO audit with detailed recommendations and issue identification",
            inputSchema={
                "type": "object", 
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "رابط الموقع للمراجعة التقنية - Website URL for technical SEO audit"
                    }
                },
                "required": ["url"]
            }
        ),
        types.Tool(
            name="keyword_extraction",
            description="استخراج الكلمات المفتاحية فقط - Extract and categorize keywords from website without full analysis",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "رابط الموقع لاستخراج الكلمات - Website URL for keyword extraction"
                    }
                },
                "required": ["url"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
    """Handle tool calls with comprehensive error handling"""
    
    logger.info(f"=== Tool called: {name} ===")
    logger.info(f"=== Arguments: {arguments} ===")
    
    url = arguments.get("url")
    if not url:
        return [types.TextContent(type="text", text="❌ خطأ: الرابط مطلوب - Error: URL is required")]
    
    try:
        logger.info(f"Starting analysis for URL: {url}")
        async with SEOWebsiteAnalyzer() as analyzer:
            
            if name == "analyze_website":
                logger.info(f"Analyzing website: {url}")
                analysis = await analyzer.analyze_website(url)
                report = format_seo_report(analysis)
                logger.info("Analysis completed successfully")
                return [types.TextContent(type="text", text=report)]
            
            elif name == "extract_semrush_terms":
                logger.info(f"Extracting SEMrush terms for: {url}")
                analysis = await analyzer.analyze_website(url)
                
                terms_report = f"""
# مصطلحات البحث في SEMrush - SEMrush Search Terms
**للموقع - For Website:** {analysis.url}

## المصطلحات الموصى بها - Recommended Search Terms:
{chr(10).join(f"• {term}" for term in analysis.semrush_search_terms)}

## الكلمات الأساسية المستهدفة - Target Primary Keywords:
{chr(10).join(f"• {keyword}" for keyword in analysis.primary_keywords[:10])}

## كيفية الاستخدام في SEMrush - How to use in SEMrush:

### 1. Organic Research (البحث العضوي)
- أدخل هذه المصطلحات لإيجاد المنافسين الذين يحتلون مراتب عالية
- اكتشف الكلمات المفتاحية التي يستهدفونها

### 2. Keyword Gap Analysis (تحليل فجوة الكلمات)
- قارن موقعك مع المنافسين باستخدام هذه المصطلحات
- اعثر على فرص الكلمات المفتاحية المفقودة

### 3. Position Tracking (تتبع المواضع)
- تتبع ترتيب موقعك لهذه الكلمات المفتاحية
- راقب التحسن بمرور الوقت

### 4. Keyword Magic Tool (أداة سحر الكلمات)
- استخدم هذه المصطلحات كبذور لاكتشاف المزيد من الفرص
- اعثر على كلمات مفتاحية طويلة الذيل

### 5. Content Gap Analysis (تحليل فجوة المحتوى)
- اكتشف موضوعات المحتوى بناءً على هذه المصطلحات
- خطط لاستراتيجية المحتوى القادمة
                """
                
                logger.info("SEMrush terms extracted successfully")
                return [types.TextContent(type="text", text=terms_report)]
            
            elif name == "competitor_analysis_terms":
                logger.info(f"Generating competitor analysis terms for: {url}")
                analysis = await analyzer.analyze_website(url)
                
                competitor_report = f"""
# مصطلحات تحليل المنافسين - Competitor Analysis Terms
**للموقع - For Website:** {analysis.url}

## مصطلحات البحث عن المنافسين - Competitor Discovery Terms:
{chr(10).join(f"• {term}" for term in analysis.competitor_terms)}

## الكلمات المفتاحية للمراقبة - Primary Keywords to Monitor:
{chr(10).join(f"• {keyword}" for keyword in analysis.primary_keywords[:10])}

## استراتيجية تحليل المنافسين في SEMrush:

### 1. Domain vs Domain (مقارنة المواقع)
- استخدم الكلمات الأساسية لإيجاد المواقع المنافسة
- قارن الأداء العضوي والمدفوع

### 2. Keyword Gap (فجوة الكلمات المفتاحية)
- اكتشف الكلمات التي يحتل عليها المنافسون مراتب وأنت لا
- حدد أولويات الكلمات الجديدة للاستهداف

### 3. Backlink Gap (فجوة الروابط الخلفية)
- اعثر على فرص بناء الروابط من تحليل المنافسين
- اكتشف المواقع التي تربط بالمنافسين وليس بك

### 4. Ad Research (بحث الإعلانات)
- اطلع على استراتيجيات المنافسين الإعلانية لهذه المصطلحات
- اكتشف النسخ الإعلانية الناجحة

### 5. Content Analysis (تحليل المحتوى)
- حدد أفضل المحتوى أداءً عند المنافسين
- خطط لمحتوى أفضل وأكثر شمولية

## معلومات إضافية - Additional Information:
- **نوع العمل:** {analysis.business_type}
- **الصناعة:** {analysis.industry_category}  
- **السوق المستهدف:** {analysis.target_country}
- **اللغة:** {analysis.target_language}
                """
                
                logger.info("Competitor analysis terms generated successfully")
                return [types.TextContent(type="text", text=competitor_report)]
            
            elif name == "technical_seo_audit":
                logger.info(f"Performing technical SEO audit for: {url}")
                analysis = await analyzer.analyze_website(url)
                
                tech_report = f"""
# مراجعة تقنية شاملة للسيو - Technical SEO Audit Report
**الموقع - Website:** {analysis.url}

## نظرة عامة - Overview
- **حالة SSL:** {'✅ آمن' if analysis.technical_seo['has_ssl'] else '❌ غير آمن'}
- **العنوان الرئيسي:** {analysis.title}
- **طول العنوان:** {analysis.technical_seo['title_length']} حرف

## تحليل Meta Tags
- **Meta Description:** {'✅' if analysis.technical_seo['meta_description']['exists'] else '❌'} 
  - الطول: {analysis.technical_seo['meta_description']['length']} حرف
  - {'✅ مناسب' if 120 <= analysis.technical_seo['meta_description']['length'] <= 160 else '⚠️ يحتاج تحسين'}
- **Robots Meta:** {'✅' if analysis.technical_seo['robots_meta'] else '❌'}
- **Viewport Meta:** {'✅' if analysis.technical_seo['viewport_meta'] else '❌'}
- **Canonical Tag:** {'✅' if analysis.technical_seo['canonical_tag'] else '❌'}
- **Lang Attribute:** {'✅' if analysis.technical_seo['lang_attribute'] else '❌'}

## هيكل العناوين - Heading Structure
- **H1:** {analysis.technical_seo['h1_count']} {'✅' if analysis.technical_seo['h1_count'] == 1 else '⚠️'}
- **H2:** {analysis.technical_seo['h2_count']} 
- **H3:** {analysis.technical_seo['h3_count']}

## الصور والوسائط - Images & Media
- **إجمالي الصور:** {analysis.technical_seo['images']}
- **صور بدون Alt Text:** {analysis.technical_seo['alt_text_missing']} {'❌' if analysis.technical_seo['alt_text_missing'] > 0 else '✅'}
- **نسبة التحسين:** {((analysis.technical_seo['images'] - analysis.technical_seo['alt_text_missing']) / analysis.technical_seo['images'] * 100):.1f}% إذا كانت الصور > 0

## الروابط - Links Analysis  
- **الروابط الداخلية:** {analysis.technical_seo['internal_links']}
- **الروابط الخارجية:** {analysis.technical_seo['external_links']}

## البيانات المنظمة - Structured Data
- **Schema Markup (JSON-LD):** {analysis.technical_seo['structured_data']['json_ld']} {'✅' if analysis.technical_seo['structured_data']['json_ld'] > 0 else '❌'}
- **Open Graph:** {analysis.technical_seo['structured_data']['open_graph']} tags {'✅' if analysis.technical_seo['structured_data']['open_graph'] > 0 else '❌'}
- **Twitter Cards:** {analysis.technical_seo['structured_data']['twitter_cards']} tags {'✅' if analysis.technical_seo['structured_data']['twitter_cards'] > 0 else '❌'}
- **Microdata:** {analysis.technical_seo['structured_data']['microdata']} {'✅' if analysis.technical_seo['structured_data']['microdata'] > 0 else '❌'}

## تحليل المحتوى - Content Analysis
- **عدد الكلمات:** {analysis.content_analysis['word_count']} {'✅' if analysis.content_analysis['word_count'] > 300 else '⚠️ قليل'}
- **عدد الفقرات:** {analysis.content_analysis['paragraph_count']}
- **متوسط الكلمات/الفقرة:** {analysis.content_analysis['avg_words_per_paragraph']:.1f}
- **سهولة القراءة:** {analysis.content_analysis['reading_ease']:.1f} {'✅' if analysis.content_analysis['reading_ease'] > 60 else '⚠️ يحتاج تحسين'}

## التوصيات التفصيلية - Detailed Recommendations
{_get_technical_recommendations(analysis.technical_seo)}

---
**النتيجة الإجمالية - Overall Score:** {_calculate_seo_score(analysis.technical_seo)}/100
                """
                
                logger.info("Technical SEO audit completed successfully")
                return [types.TextContent(type="text", text=tech_report)]
            
            elif name == "keyword_extraction":
                logger.info(f"Extracting keywords for: {url}")
                analysis = await analyzer.analyze_website(url)
                
                keyword_report = f"""
# استخراج الكلمات المفتاحية - Keyword Extraction Report
**الموقع - Website:** {analysis.url}

## الكلمات المفتاحية الأساسية - Primary Keywords ({len(analysis.primary_keywords)})
{chr(10).join(f"• {keyword}" for keyword in analysis.primary_keywords)}

## الكلمات المفتاحية الثانوية - Secondary Keywords ({len(analysis.secondary_keywords)})
{chr(10).join(f"• {keyword}" for keyword in analysis.secondary_keywords)}

## تحليل الكلمات - Keywords Analysis
- **إجمالي الكلمات الأساسية:** {len(analysis.primary_keywords)}
- **إجمالي الكلمات الثانوية:** {len(analysis.secondary_keywords)}
- **نوع المحتوى:** {'عربي' if analysis.content_analysis['has_arabic_content'] else 'إنجليزي'}
- **الصناعة:** {analysis.industry_category}
- **السوق المستهدف:** {analysis.target_country}

## اقتراحات للاستخدام - Usage Recommendations
### في تحسين المحتوى:
- استخدم الكلمات الأساسية في العناوين (H1, H2)
- ادرج الكلمات الثانوية في النص الأساسي
- أنشئ محتوى يركز على 2-3 كلمات أساسية

### في البحث عن الكلمات:
- ابحث عن حجم البحث لهذه الكلمات في SEMrush أو Google Keyword Planner
- اكتشف الكلمات طويلة الذيل المرتبطة
- راقب ترتيب المنافسين لهذه الكلمات

### في إنشاء المحتوى:
- خطط لصفحات مستقلة للكلمات الأساسية المهمة
- استخدم الكلمات الثانوية في المقالات والأوصاف
- أنشئ محتوى شامل يغطي مواضيع متعلقة
                """
                
                logger.info("Keywords extracted successfully")
                return [types.TextContent(type="text", text=keyword_report)]
            
            else:
                logger.warning(f"Unknown tool requested: {name}")
                return [types.TextContent(type="text", text=f"❌ أداة غير معروفة - Unknown tool: {name}")]
    
    except Exception as e:
        logger.error(f"Error in tool {name} for URL {url}: {str(e)}", exc_info=True)
        return [types.TextContent(
            type="text", 
            text=f"❌ خطأ في تحليل الموقع - Error analyzing website: {str(e)}\n\nتأكد من أن الرابط صحيح ويمكن الوصول إليه."
        )]
    
    except Exception as e:
        logger.error(f"Error in tool {name} for URL {url}: {str(e)}")
        return [types.TextContent(
            type="text", 
            text=f"❌ خطأ في تحليل الموقع - Error analyzing website: {str(e)}\n\nتأكد من أن الرابط صحيح ويمكن الوصول إليه."
        )]

async def main():
    """Run the SEO analyzer MCP server"""
    logger.info("Starting SEO Website Analyzer MCP Server...")
    
    try:
        # Run the server using stdin/stdout streams
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="seo-website-analyzer",
                    server_version="1.0.0",
                    capabilities=server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )
    except Exception as e:
        logger.error(f"Server error: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())