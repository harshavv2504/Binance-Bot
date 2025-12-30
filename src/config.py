"""
Configuration management for the Binance Futures Trading Bot.

This module handles loading and validating environment variables,
providing centralized access to configuration settings.
"""

import os
from typing import Optional
from dotenv import load_dotenv
from .exceptions import ConfigurationError


class Config:
    """
    Configuration manager for bot settings.
    
    Loads configuration from environment variables and provides
    type-safe access to configuration values.
    """
    
    # Class-level cache for loaded configuration
    _loaded = False
    _api_key: Optional[str] = None
    _api_secret: Optional[str] = None
    _testnet: bool = True
    _log_level: str = "INFO"
    _max_retries: int = 3
    
    @classmethod
    def load_env(cls) -> None:
        """
        Load environment variables from .env file.
        
        This method should be called once at application startup.
        """
        if not cls._loaded:
            load_dotenv()
            cls._api_key = os.getenv("BINANCE_API_KEY")
            cls._api_secret = os.getenv("BINANCE_API_SECRET")
            cls._testnet = os.getenv("BINANCE_TESTNET", "True").lower() == "true"
            cls._log_level = os.getenv("LOG_LEVEL", "INFO").upper()
            
            try:
                cls._max_retries = int(os.getenv("MAX_RETRY_ATTEMPTS", "3"))
            except ValueError:
                cls._max_retries = 3
            
            cls._loaded = True
    
    @classmethod
    def get_api_key(cls) -> str:
        """
        Get Binance API key from environment.
        
        Returns:
            API key string
            
        Raises:
            ConfigurationError: If API key is not configured
        """
        if not cls._loaded:
            cls.load_env()
        
        if not cls._api_key:
            raise ConfigurationError(
                "BINANCE_API_KEY not found in environment variables",
                missing_vars=["BINANCE_API_KEY"]
            )
        
        return cls._api_key
    
    @classmethod
    def get_api_secret(cls) -> str:
        """
        Get Binance API secret from environment.
        
        Returns:
            API secret string
            
        Raises:
            ConfigurationError: If API secret is not configured
        """
        if not cls._loaded:
            cls.load_env()
        
        if not cls._api_secret:
            raise ConfigurationError(
                "BINANCE_API_SECRET not found in environment variables",
                missing_vars=["BINANCE_API_SECRET"]
            )
        
        return cls._api_secret
    
    @classmethod
    def get_testnet_url(cls) -> str:
        """
        Get Binance testnet URL.
        
        Returns:
            Testnet URL string
        """
        return "https://testnet.binancefuture.com"
    
    @classmethod
    def is_testnet(cls) -> bool:
        """
        Check if running in testnet mode.
        
        Returns:
            True if testnet mode is enabled, False otherwise
        """
        if not cls._loaded:
            cls.load_env()
        
        return cls._testnet
    
    @classmethod
    def get_max_retries(cls) -> int:
        """
        Get maximum retry attempts for API calls.
        
        Returns:
            Maximum number of retry attempts
        """
        if not cls._loaded:
            cls.load_env()
        
        return cls._max_retries
    
    @classmethod
    def get_log_level(cls) -> str:
        """
        Get logging level.
        
        Returns:
            Log level string (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        if not cls._loaded:
            cls.load_env()
        
        return cls._log_level
    
    @classmethod
    def validate_config(cls) -> bool:
        """
        Validate that all required configuration is present.
        
        Returns:
            True if configuration is valid
            
        Raises:
            ConfigurationError: If required configuration is missing
        """
        if not cls._loaded:
            cls.load_env()
        
        missing_vars = []
        
        if not cls._api_key:
            missing_vars.append("BINANCE_API_KEY")
        
        if not cls._api_secret:
            missing_vars.append("BINANCE_API_SECRET")
        
        if missing_vars:
            raise ConfigurationError(
                f"Missing required environment variables: {', '.join(missing_vars)}",
                missing_vars=missing_vars
            )
        
        return True
    
    @classmethod
    def reset(cls) -> None:
        """
        Reset configuration cache.
        
        This method is primarily used for testing purposes.
        """
        cls._loaded = False
        cls._api_key = None
        cls._api_secret = None
        cls._testnet = True
        cls._log_level = "INFO"
        cls._max_retries = 3
