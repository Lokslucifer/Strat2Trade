from abc import ABC, abstractmethod
from typing import Any, Dict, List, Callable, Optional
import pandas as pd
from datetime import datetime
from langchain_core.tools import tool
from data_fetcher.social.utils import TimeWindow

class NewsDataFetcherInterface(ABC):
    """
    Abstract interface for fetching news data.

    Concrete implementations should provide platform-specific fetchers, 
    e.g., `GoogleNewsFetcher`, `BingNewsFetcher`, etc.
    """

    @abstractmethod
    def fetch_news_by_query(
        self,
        query: str,
        window: TimeWindow
    ) -> pd.DataFrame:
        """
        Fetch news articles matching a search query within a specified time window.

        Args:
            query (str): Search query or ticker symbol. Examples:
                - Stock ticker: "TCS.NS", "$TCS"
                - Keyword or phrase: "Why TCS is falling"
            window (TimeWindow): Time Window to look back from `current date and time`. 
        
        Returns:
            pd.DataFrame: DataFrame containing the fetched news articles.
        """

        pass

    @abstractmethod

    def fetch_news_by_topic(
        self,
        topic: str,
        window: TimeWindow
    ) -> pd.DataFrame:
        
        """
        Fetch news articles related to a specific topic within a specified time window.

        Args:
            topic (str): Topic or category of news to fetch.Available topics are: ('WORLD, NATION, BUSINESS, TECHNOLOGY, ENTERTAINMENT, SPORTS, SCIENCE, HEALTH', 'POLITICS, CELEBRITIES, TV, MUSIC, MOVIES, THEATER, SOCCER, CYCLING, MOTOR SPORTS, TENNIS, COMBAT SPORTS, BASKETBALL, BASEBALL, FOOTBALL, SPORTS BETTING, WATER SPORTS, HOCKEY, GOLF, CRICKET, RUGBY, ECONOMY, PERSONAL FINANCE, FINANCE, DIGITAL CURRENCIES, MOBILE, ENERGY, GAMING, INTERNET SECURITY, GADGETS, VIRTUAL REALITY, ROBOTICS, NUTRITION, PUBLIC HEALTH, MENTAL HEALTH, MEDICINE, SPACE, WILDLIFE, ENVIRONMENT, NEUROSCIENCE, PHYSICS, GEOLOGY, PALEONTOLOGY, SOCIAL SCIENCES, EDUCATION, JOBS, ONLINE EDUCATION, HIGHER EDUCATION, VEHICLES, ARTS-DESIGN, BEAUTY, FOOD, TRAVEL, SHOPPING, HOME, OUTDOORS, FASHION, BITCOIN, CRYPTOCURRENCIES')
            window (TimeWindow): Time Window to look back from `current date and time`. 

        Returns:
            pd.DataFrame: DataFrame containing the fetched news articles.
        """
        pass










