"""
Binance Client Wrapper for the Binance Futures Trading Bot.

This module provides a robust wrapper around the python-binance library
with automatic retry logic, error handling, and connection validation.
"""

import time
from typing import Dict, Any, List, Optional, Callable
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from .config import Config
from .exceptions import APIError, ConfigurationError
from .logger_config import get_logger


logger = get_logger(__name__)


class BinanceClientWrapper:
    """
    Wrapper for Binance Futures API client.
    
    Provides enhanced functionality including:
    - Automatic connection validation
    - Retry logic with exponential backoff
    - Error normalization
    - Request/response logging
    - Symbol information caching
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        testnet: bool = True
    ):
        """
        Initialize Binance client wrapper.
        
        Args:
            api_key: Binance API key (if None, loads from config)
            api_secret: Binance API secret (if None, loads from config)
            testnet: Whether to use testnet (default: True)
            
        Raises:
            ConfigurationError: If credentials are missing
            APIError: If connection validation fails
        """
        # Load credentials from config if not provided
        if api_key is None:
            api_key = Config.get_api_key()
        if api_secret is None:
            api_secret = Config.get_api_secret()
        
        self.testnet = testnet
        self._exchange_info_cache: Optional[Dict[str, Any]] = None
        self._symbol_info_cache: Dict[str, Dict[str, Any]] = {}
        
        # Initialize Binance client
        try:
            self.client = Client(api_key, api_secret, testnet=testnet)
            
            # Set testnet URL if in testnet mode
            if testnet:
                self.client.API_URL = 'https://testnet.binancefuture.com'
            
            logger.info(f"Binance client initialized (testnet={testnet})")
            
            # Validate connection
            self.validate_connection()
            
            # Cache exchange info
            self._cache_exchange_info()
            
        except Exception as e:
            logger.critical(f"Failed to initialize Binance client: {str(e)}")
            raise APIError(f"Client initialization failed: {str(e)}")
    
    def validate_connection(self) -> bool:
        """
        Test connection to Binance API.
        
        Returns:
            True if connection is successful
            
        Raises:
            APIError: If connection test fails
        """
        try:
            logger.debug("Testing connection to Binance API...")
            
            # Test connection by getting server time
            server_time = self.client.get_server_time()
            
            logger.info(f"Connection validated. Server time: {server_time['serverTime']}")
            return True
            
        except BinanceAPIException as e:
            logger.error(f"API connection test failed: {e.message} (code: {e.code})")
            raise APIError(f"Connection validation failed: {e.message}", code=e.code)
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            raise APIError(f"Connection validation failed: {str(e)}")
    
    def _cache_exchange_info(self) -> None:
        """
        Fetch and cache exchange information for all symbols.
        """
        try:
            logger.debug("Fetching exchange information...")
            self._exchange_info_cache = self.client.futures_exchange_info()
            
            # Cache individual symbol info for quick lookup
            for symbol_data in self._exchange_info_cache.get('symbols', []):
                symbol = symbol_data['symbol']
                self._symbol_info_cache[symbol] = symbol_data
            
            logger.info(f"Cached exchange info for {len(self._symbol_info_cache)} symbols")
            
        except Exception as e:
            logger.warning(f"Failed to cache exchange info: {str(e)}")
    
    def get_symbol_info(self, symbol: str) -> Dict[str, Any]:
        """
        Fetch trading rules for a symbol.
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT')
            
        Returns:
            Dictionary containing symbol information
            
        Raises:
            APIError: If symbol not found or API error occurs
        """
        # Check cache first
        if symbol in self._symbol_info_cache:
            logger.debug(f"Retrieved symbol info for {symbol} from cache")
            return self._symbol_info_cache[symbol]
        
        # If not in cache, refresh exchange info
        self._cache_exchange_info()
        
        if symbol in self._symbol_info_cache:
            return self._symbol_info_cache[symbol]
        
        # Symbol not found
        available_symbols = list(self._symbol_info_cache.keys())[:10]
        logger.error(f"Symbol {symbol} not found. Available symbols: {available_symbols}...")
        raise APIError(f"Symbol {symbol} not found on Binance Futures")
    
    def get_account_balance(self) -> float:
        """
        Get available USDT balance.
        
        Returns:
            Available USDT balance as float
            
        Raises:
            APIError: If balance retrieval fails
        """
        try:
            logger.debug("Fetching account balance...")
            
            account_info = self._retry_request(self.client.futures_account)
            
            # Find USDT balance
            for asset in account_info.get('assets', []):
                if asset['asset'] == 'USDT':
                    balance = float(asset['availableBalance'])
                    logger.info(f"Available USDT balance: {balance}")
                    return balance
            
            logger.warning("USDT balance not found in account")
            return 0.0
            
        except Exception as e:
            logger.error(f"Failed to get account balance: {str(e)}")
            raise APIError(f"Balance retrieval failed: {str(e)}")
    
    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Place an order with retry logic.
        
        Args:
            symbol: Trading pair symbol
            side: Order side (BUY or SELL)
            order_type: Order type (MARKET, LIMIT, STOP, etc.)
            quantity: Order quantity
            price: Order price (required for LIMIT orders)
            **kwargs: Additional order parameters
            
        Returns:
            Order response dictionary
            
        Raises:
            APIError: If order placement fails
        """
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity,
        }
        
        if price is not None:
            order_params['price'] = price
        
        # Add any additional parameters
        order_params.update(kwargs)
        
        logger.debug(f"Placing order with params: {order_params}")
        
        try:
            response = self._retry_request(
                self.client.futures_create_order,
                **order_params
            )
            
            logger.debug(f"Order response: {response}")
            logger.info(f"Order placed successfully: ID={response.get('orderId')}")
            
            return response
            
        except BinanceAPIException as e:
            logger.error(f"Order placement failed: {e.message} (code: {e.code})")
            raise APIError(f"Order placement failed: {e.message}", code=e.code)
        except Exception as e:
            logger.error(f"Order placement failed: {str(e)}")
            raise APIError(f"Order placement failed: {str(e)}")
    
    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """
        Cancel a specific order.
        
        Args:
            symbol: Trading pair symbol
            order_id: Order ID to cancel
            
        Returns:
            Cancellation response dictionary
            
        Raises:
            APIError: If cancellation fails
        """
        try:
            logger.debug(f"Cancelling order {order_id} for {symbol}")
            
            response = self._retry_request(
                self.client.futures_cancel_order,
                symbol=symbol,
                orderId=order_id
            )
            
            logger.info(f"Order {order_id} cancelled successfully")
            return response
            
        except BinanceAPIException as e:
            logger.error(f"Order cancellation failed: {e.message} (code: {e.code})")
            raise APIError(f"Order cancellation failed: {e.message}", code=e.code)
        except Exception as e:
            logger.error(f"Order cancellation failed: {str(e)}")
            raise APIError(f"Order cancellation failed: {str(e)}")
    
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all open orders.
        
        Args:
            symbol: Optional symbol to filter orders
            
        Returns:
            List of open orders
            
        Raises:
            APIError: If retrieval fails
        """
        try:
            logger.debug(f"Fetching open orders{f' for {symbol}' if symbol else ''}")
            
            params = {}
            if symbol:
                params['symbol'] = symbol
            
            orders = self._retry_request(
                self.client.futures_get_open_orders,
                **params
            )
            
            logger.info(f"Retrieved {len(orders)} open orders")
            return orders
            
        except BinanceAPIException as e:
            logger.error(f"Failed to get open orders: {e.message} (code: {e.code})")
            raise APIError(f"Failed to get open orders: {e.message}", code=e.code)
        except Exception as e:
            logger.error(f"Failed to get open orders: {str(e)}")
            raise APIError(f"Failed to get open orders: {str(e)}")
    
    def get_order_status(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """
        Check status of a specific order.
        
        Args:
            symbol: Trading pair symbol
            order_id: Order ID to check
            
        Returns:
            Order status dictionary
            
        Raises:
            APIError: If status check fails
        """
        try:
            logger.debug(f"Checking status of order {order_id} for {symbol}")
            
            order = self._retry_request(
                self.client.futures_get_order,
                symbol=symbol,
                orderId=order_id
            )
            
            logger.debug(f"Order {order_id} status: {order.get('status')}")
            return order
            
        except BinanceAPIException as e:
            logger.error(f"Failed to get order status: {e.message} (code: {e.code})")
            raise APIError(f"Failed to get order status: {e.message}", code=e.code)
        except Exception as e:
            logger.error(f"Failed to get order status: {str(e)}")
            raise APIError(f"Failed to get order status: {str(e)}")
    
    def _retry_request(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute API request with exponential backoff retry.
        
        Args:
            func: Function to execute
            *args: Positional arguments for function
            **kwargs: Keyword arguments for function
            
        Returns:
            Function result
            
        Raises:
            APIError: If all retry attempts fail
        """
        max_attempts = Config.get_max_retries()
        base_delay = 1.0
        
        for attempt in range(max_attempts):
            try:
                logger.debug(f"API request attempt {attempt + 1}/{max_attempts}")
                return func(*args, **kwargs)
                
            except (BinanceRequestException, ConnectionError, TimeoutError) as e:
                if attempt == max_attempts - 1:
                    # Last attempt failed
                    logger.error(f"Max retries ({max_attempts}) exceeded")
                    raise APIError(f"Max retries exceeded: {str(e)}")
                
                # Calculate delay with exponential backoff
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    f"Request failed: {str(e)}. "
                    f"Retrying in {delay}s (attempt {attempt + 1}/{max_attempts})"
                )
                time.sleep(delay)
                
            except BinanceAPIException as e:
                # Don't retry on API errors (authentication, validation, etc.)
                logger.error(f"API error (no retry): {e.message} (code: {e.code})")
                raise APIError(e.message, code=e.code)
