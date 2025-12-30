"""
Input validation utilities for the Binance Futures Trading Bot.

This module provides comprehensive validation for all trading parameters
including symbols, quantities, prices, and balances.
"""

from typing import Dict, Any, Optional
from decimal import Decimal, ROUND_DOWN
from .client import BinanceClientWrapper
from .exceptions import ValidationError, InsufficientBalanceError
from .logger_config import get_logger


logger = get_logger(__name__)


class Validator:
    """
    Input validation utilities for trading operations.
    
    Provides validation methods for all trading parameters with
    detailed error messages and logging.
    """
    
    # Fee rate for taker orders (0.04%)
    FEE_RATE = 0.0004
    
    def __init__(self, client: BinanceClientWrapper):
        """
        Initialize validator with Binance client.
        
        Args:
            client: BinanceClientWrapper instance for symbol info
        """
        self.client = client
        logger.debug("Validator initialized")
    
    def validate_symbol(self, symbol: str) -> str:
        """
        Validate symbol exists on Binance Futures.
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT')
            
        Returns:
            Validated symbol string (uppercase)
            
        Raises:
            ValidationError: If symbol is invalid or not found
        """
        if not symbol or not isinstance(symbol, str):
            raise ValidationError(
                "Symbol must be a non-empty string",
                parameter="symbol"
            )
        
        symbol = symbol.upper()
        
        try:
            # This will raise APIError if symbol not found
            symbol_info = self.client.get_symbol_info(symbol)
            logger.debug(f"Symbol {symbol} validated successfully")
            return symbol
            
        except Exception as e:
            # Get list of available symbols for helpful error message
            available = list(self.client._symbol_info_cache.keys())[:20]
            error_msg = (
                f"Symbol '{symbol}' not found on Binance Futures. "
                f"Available symbols include: {', '.join(available)}..."
            )
            logger.error(error_msg)
            raise ValidationError(error_msg, parameter="symbol")
    
    def validate_side(self, side: str) -> str:
        """
        Validate and normalize order side (BUY/SELL).
        
        Args:
            side: Order side (case-insensitive)
            
        Returns:
            Normalized side string (uppercase: 'BUY' or 'SELL')
            
        Raises:
            ValidationError: If side is invalid
        """
        if not side or not isinstance(side, str):
            raise ValidationError(
                "Side must be a non-empty string",
                parameter="side"
            )
        
        side = side.upper()
        
        if side not in ['BUY', 'SELL']:
            raise ValidationError(
                f"Invalid side '{side}'. Must be 'BUY' or 'SELL'",
                parameter="side"
            )
        
        logger.debug(f"Side '{side}' validated successfully")
        return side
    
    def validate_quantity(self, symbol: str, quantity: float) -> float:
        """
        Validate quantity against LOT_SIZE filter.
        
        Args:
            symbol: Trading pair symbol
            quantity: Order quantity
            
        Returns:
            Validated and rounded quantity
            
        Raises:
            ValidationError: If quantity is invalid
        """
        if quantity <= 0:
            raise ValidationError(
                f"Quantity must be positive, got {quantity}",
                parameter="quantity"
            )
        
        # Get symbol info
        symbol_info = self.client.get_symbol_info(symbol)
        
        # Find LOT_SIZE filter
        lot_size_filter = None
        for f in symbol_info.get('filters', []):
            if f['filterType'] == 'LOT_SIZE':
                lot_size_filter = f
                break
        
        if not lot_size_filter:
            logger.warning(f"LOT_SIZE filter not found for {symbol}")
            return quantity
        
        min_qty = float(lot_size_filter['minQty'])
        max_qty = float(lot_size_filter['maxQty'])
        step_size = float(lot_size_filter['stepSize'])
        
        # Check minimum quantity
        if quantity < min_qty:
            raise ValidationError(
                f"Quantity {quantity} below minimum {min_qty} for {symbol}",
                parameter="quantity"
            )
        
        # Check maximum quantity
        if quantity > max_qty:
            raise ValidationError(
                f"Quantity {quantity} exceeds maximum {max_qty} for {symbol}",
                parameter="quantity"
            )
        
        # Round to step size
        rounded_qty = self._round_to_step_size(quantity, step_size)
        
        if rounded_qty != quantity:
            logger.debug(f"Quantity rounded from {quantity} to {rounded_qty}")
        
        logger.debug(f"Quantity {rounded_qty} validated for {symbol}")
        return rounded_qty
    
    def validate_price(self, symbol: str, price: float) -> float:
        """
        Validate price against PRICE_FILTER.
        
        Args:
            symbol: Trading pair symbol
            price: Order price
            
        Returns:
            Validated and rounded price
            
        Raises:
            ValidationError: If price is invalid
        """
        if price <= 0:
            raise ValidationError(
                f"Price must be positive, got {price}",
                parameter="price"
            )
        
        # Get symbol info
        symbol_info = self.client.get_symbol_info(symbol)
        
        # Find PRICE_FILTER
        price_filter = None
        for f in symbol_info.get('filters', []):
            if f['filterType'] == 'PRICE_FILTER':
                price_filter = f
                break
        
        if not price_filter:
            logger.warning(f"PRICE_FILTER not found for {symbol}")
            return price
        
        min_price = float(price_filter['minPrice'])
        max_price = float(price_filter['maxPrice'])
        tick_size = float(price_filter['tickSize'])
        
        # Check minimum price
        if price < min_price:
            raise ValidationError(
                f"Price {price} below minimum {min_price} for {symbol}",
                parameter="price"
            )
        
        # Check maximum price
        if price > max_price:
            raise ValidationError(
                f"Price {price} exceeds maximum {max_price} for {symbol}",
                parameter="price"
            )
        
        # Round to tick size
        rounded_price = self._round_to_step_size(price, tick_size)
        
        if rounded_price != price:
            logger.debug(f"Price rounded from {price} to {rounded_price}")
        
        logger.debug(f"Price {rounded_price} validated for {symbol}")
        return rounded_price
    
    def validate_balance(self, required_usdt: float) -> bool:
        """
        Check sufficient USDT balance including fee buffer.
        
        Args:
            required_usdt: Required USDT amount
            
        Returns:
            True if balance is sufficient
            
        Raises:
            InsufficientBalanceError: If balance is insufficient
        """
        # Get current balance
        available_balance = self.client.get_account_balance()
        
        # Calculate required amount with fee buffer
        required_with_fees = required_usdt * (1 + self.FEE_RATE)
        
        logger.debug(
            f"Balance check: Required={required_with_fees:.2f} USDT "
            f"(including {self.FEE_RATE*100}% fee), Available={available_balance:.2f} USDT"
        )
        
        if available_balance < required_with_fees:
            error_msg = (
                f"Insufficient balance. "
                f"Required: {required_with_fees:.2f} USDT "
                f"(including fees), Available: {available_balance:.2f} USDT"
            )
            logger.error(error_msg)
            raise InsufficientBalanceError(
                error_msg,
                required=required_with_fees,
                available=available_balance
            )
        
        logger.info(f"Balance sufficient: {available_balance:.2f} USDT available")
        return True
    
    def validate_leverage(self, leverage: int) -> int:
        """
        Validate leverage is within allowed range (1-125).
        
        Args:
            leverage: Leverage value
            
        Returns:
            Validated leverage value
            
        Raises:
            ValidationError: If leverage is out of range
        """
        if not isinstance(leverage, int):
            try:
                leverage = int(leverage)
            except (ValueError, TypeError):
                raise ValidationError(
                    f"Leverage must be an integer, got {type(leverage).__name__}",
                    parameter="leverage"
                )
        
        if leverage < 1 or leverage > 125:
            raise ValidationError(
                f"Leverage must be between 1 and 125, got {leverage}",
                parameter="leverage"
            )
        
        logger.debug(f"Leverage {leverage} validated")
        return leverage
    
    def check_price_deviation(
        self,
        symbol: str,
        price: float,
        threshold: float = 0.05
    ) -> float:
        """
        Calculate price deviation from current market price.
        
        Args:
            symbol: Trading pair symbol
            price: Limit price to check
            threshold: Warning threshold (default: 5%)
            
        Returns:
            Deviation percentage (absolute value)
        """
        try:
            # Get current market price
            ticker = self.client.client.futures_symbol_ticker(symbol=symbol)
            current_price = float(ticker['price'])
            
            # Calculate deviation
            deviation = abs(price - current_price) / current_price
            
            logger.debug(
                f"Price deviation for {symbol}: {deviation*100:.2f}% "
                f"(limit={price}, market={current_price})"
            )
            
            # Log warning if deviation exceeds threshold
            if deviation > threshold:
                logger.warning(
                    f"Limit price {price} is {deviation*100:.2f}% away from "
                    f"current market price {current_price} for {symbol}"
                )
            
            return deviation
            
        except Exception as e:
            logger.warning(f"Could not check price deviation: {str(e)}")
            return 0.0
    
    def _round_to_step_size(self, value: float, step_size: float) -> float:
        """
        Round value to valid step size.
        
        Args:
            value: Value to round
            step_size: Step size for rounding
            
        Returns:
            Rounded value
        """
        if step_size == 0:
            return value
        
        # Use Decimal for precise rounding
        value_decimal = Decimal(str(value))
        step_decimal = Decimal(str(step_size))
        
        # Calculate number of steps
        steps = (value_decimal / step_decimal).quantize(Decimal('1'), rounding=ROUND_DOWN)
        
        # Calculate rounded value
        rounded = float(steps * step_decimal)
        
        return rounded
