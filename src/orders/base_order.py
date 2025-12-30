"""
Base order class for the Binance Futures Trading Bot.

This module defines the abstract base class for all order types,
providing common functionality and interface.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from ..client import BinanceClientWrapper
from ..validators import Validator
from ..models import OrderResponse, OrderSide, OrderType, OrderStatus
from ..logger_config import get_logger


class BaseOrder(ABC):
    """
    Abstract base class for all order types.
    
    Provides common attributes and methods shared across all order implementations.
    Subclasses must implement validate() and execute() methods.
    """
    
    def __init__(
        self,
        client: BinanceClientWrapper,
        validator: Validator,
        symbol: str,
        side: str,
        quantity: float
    ):
        """
        Initialize base order.
        
        Args:
            client: Binance client wrapper instance
            validator: Validator instance
            symbol: Trading pair symbol
            side: Order side (BUY or SELL)
            quantity: Order quantity
        """
        self.client = client
        self.validator = validator
        self.symbol = symbol.upper()
        self.side = side.upper()
        self.quantity = quantity
        self.logger = get_logger(self.__class__.__name__)
        
        self.logger.debug(
            f"Initialized {self.__class__.__name__}: "
            f"symbol={self.symbol}, side={self.side}, quantity={self.quantity}"
        )
    
    @abstractmethod
    def validate(self) -> bool:
        """
        Validate order parameters.
        
        Returns:
            True if validation passes
            
        Raises:
            ValidationError: If validation fails
        """
        pass
    
    @abstractmethod
    def execute(self) -> Dict[str, Any]:
        """
        Execute the order.
        
        Returns:
            Order response dictionary
            
        Raises:
            OrderExecutionError: If execution fails
        """
        pass
    
    def calculate_notional(self, price: float) -> float:
        """
        Calculate order value in USDT.
        
        Args:
            price: Order price
            
        Returns:
            Order value (quantity * price)
        """
        notional = self.quantity * price
        self.logger.debug(
            f"Calculated notional: {self.quantity} * {price} = {notional} USDT"
        )
        return notional
    
    def check_margin(self, required_usdt: float) -> bool:
        """
        Verify sufficient margin for order.
        
        Args:
            required_usdt: Required USDT amount
            
        Returns:
            True if margin is sufficient
            
        Raises:
            InsufficientBalanceError: If margin is insufficient
        """
        self.logger.debug(f"Checking margin for {required_usdt} USDT")
        return self.validator.validate_balance(required_usdt)
    
    def format_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Standardize order response format.
        
        Args:
            response: Raw response from Binance API
            
        Returns:
            Standardized response dictionary
        """
        try:
            # Create OrderResponse object
            order_response = OrderResponse.from_binance_response(response)
            
            # Convert to dictionary
            formatted = order_response.to_dict()
            
            self.logger.debug(f"Formatted order response: {formatted}")
            return formatted
            
        except Exception as e:
            self.logger.warning(f"Could not format response: {str(e)}")
            return response
    
    def log_order_details(self, **kwargs) -> None:
        """
        Log order details before execution.
        
        Args:
            **kwargs: Additional order parameters to log
        """
        details = {
            'symbol': self.symbol,
            'side': self.side,
            'quantity': self.quantity,
            **kwargs
        }
        
        details_str = ', '.join(f"{k}={v}" for k, v in details.items())
        self.logger.info(f"Order details: {details_str}")
    
    def log_execution_result(
        self,
        order_id: int,
        status: str,
        executed_qty: float,
        executed_price: Optional[float] = None
    ) -> None:
        """
        Log order execution result.
        
        Args:
            order_id: Order ID
            status: Order status
            executed_qty: Executed quantity
            executed_price: Average execution price
        """
        result_msg = (
            f"Order executed: ID={order_id}, Status={status}, "
            f"ExecutedQty={executed_qty}"
        )
        
        if executed_price:
            result_msg += f", AvgPrice={executed_price}"
            total = executed_qty * executed_price
            result_msg += f", Total={total:.2f} USDT"
        
        self.logger.info(result_msg)
    
    def _validate_common_parameters(self) -> None:
        """
        Validate common parameters (symbol, side, quantity).
        
        Raises:
            ValidationError: If validation fails
        """
        self.logger.debug("Validating common parameters...")
        
        # Validate symbol
        self.symbol = self.validator.validate_symbol(self.symbol)
        
        # Validate side
        self.side = self.validator.validate_side(self.side)
        
        # Validate quantity
        self.quantity = self.validator.validate_quantity(self.symbol, self.quantity)
        
        self.logger.info("Common parameters validated successfully")
