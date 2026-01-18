
import pandas as pd
from datetime import datetime
from data_fetcher.social.news.interface import NewsDataFetcherInterface
from gnews import GNews
from core.time import Clock
from langchain_core.tools import tool
from data_fetcher.social.utils import inherit_doc
from data_fetcher.social.utils import TimeWindow,get_period_date


class GoogleNewsFetcher(NewsDataFetcherInterface):
    """
    Implementation for Google News using gnews.
    Fetches top articles based on relevance.
    """
    def __init__(self,country_code='IND',max_limit=10):
        self.google_news = GNews(
            country=country_code,     
            max_results=max_limit)

        self.source="Google News"
          
    @inherit_doc(NewsDataFetcherInterface) 
    def fetch_news_by_query(
        self,
        query: str,
        window:TimeWindow
    ) -> pd.DataFrame:
        """
        Fetches Data From Google News API
        """
   
        until =Clock.now()
        since,until=get_period_date(until,window)
        self.google_news.start_date=since
        self.google_news.end_date=until
        articles=self.google_news.get_news(query)
          
        data = []
        for art in articles:
            text = art['title'] + "\n" + art.get('description', '')
            pub_date = datetime.strptime(art['published date'], "%a, %d %b %Y %H:%M:%S GMT")
            data.append({
                'id': art['url'],
                'datetime': pub_date,
                'text': text,
                'user': art['publisher']['title'],
                'source': 'Google News',
                'url': art['url'],
            })
        
        return pd.DataFrame(data)
    

    @inherit_doc(NewsDataFetcherInterface)
    def fetch_news_by_topic(
        self,
        topic: str,
        window:str
    ) -> pd.DataFrame:
        """
        Fetches Data From Google News API.

        Topic Supported:
        WORLD, NATION, BUSINESS, TECHNOLOGY, ENTERTAINMENT, SPORTS, SCIENCE, HEALTH, POLITICS, CELEBRITIES, TV, MUSIC, MOVIES, THEATER, SOCCER, CYCLING, MOTOR SPORTS, TENNIS,
        COMBAT SPORTS, BASKETBALL, BASEBALL, FOOTBALL, SPORTS BETTING, WATER SPORTS, HOCKEY, GOLF,  CRICKET, RUGBY, ECONOMY, PERSONAL FINANCE, FINANCE, DIGITAL CURRENCIES,
        MOBILE, ENERGY, GAMING, INTERNET SECURITY, GADGETS, VIRTUAL REALITY, ROBOTICS, NUTRITION, PUBLIC HEALTH, MENTAL HEALTH, MEDICINE, SPACE, WILDLIFE, ENVIRONMENT, 
        NEUROSCIENCE, PHYSICS, GEOLOGY, PALEONTOLOGY, SOCIAL SCIENCES, EDUCATION, JOBS, ONLINE EDUCATION, HIGHER EDUCATION, VEHICLES, ARTS-DESIGN, BEAUTY, FOOD, TRAVEL, 
        SHOPPING, HOME, OUTDOORS, FASHION

        """

        until=Clock.now()
        since,until=get_period_date(until,window)
        self.google_news.start_date=since
        self.google_news.end_date=until
        articles=self.google_news.get_news_by_topic(topic)
        
        data = []
        for art in articles:
            text = art['title'] + "\n" + art.get('description', '')
            pub_date = datetime.strptime(art['published date'], "%a, %d %b %Y %H:%M:%S GMT")
            data.append({
                'id': art['url'],
                'datetime': pub_date,
                'text': text,
                'user': art['publisher']['title'],
                'source': 'Google News',
                'url': art['url'],
            })
        
        return pd.DataFrame(data)



   