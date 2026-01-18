
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Callable, Optional
import pandas as pd
from datetime import datetime
from langchain_core.tools import tool
from constants.external.social_data_fetcher import

class AbstractSocialMediaDataFetcher(ABC):
    """
    Abstract interface for fetching social media data such as posts, comments, or mentions.

    Concrete implementations should implement platform-specific fetchers, e.g.,
    `SnScrapeTwitterFetcher`, `RedditPrawFetcher`, etc.
    """

    @abstractmethod
    def fetch_posts_by_query(
        self,
        query: str,
        past_period_limit: str
    ) -> pd.DataFrame:
        """
        Fetch social media posts matching a search query within a specified time window.

        Args:
            query (str): Search query or ticker symbol. Examples:
                - Stock ticker: "TCS.NS", "$TCS"
                - Keyword or question: "Why TCS is falling"
            past_period_limit (str): Time period to look back from `current date and time`. Supported units:
                - 'h' for hours (e.g., "1h")
                - 'd' for days (e.g., "1d")

        Returns:
            pd.DataFrame: DataFrame containing the fetched posts with columns:
                - 'id' (str): Unique identifier of the post
                - 'datetime' (datetime): Timestamp of the post
                - 'text' (str): Post content
                - 'user' (str): User or author of the post
                - 'source' (str): Platform/source of the post
                - 'url' (str): Link to the post
                - 'sentiment' (float or str): Sentiment score or label of the post

        Notes:
            - Concrete implementations must handle platform-specific API limitations.
            - The returned DataFrame should be normalized with consistent column names.
        """
        pass
