"""
Data models for the Binance Futures Trading Bot.

This module defines dataclasses and enums for structured data representation
throughout the application.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Dict, Any


class OrderStatus(Enum):
    """Order status enumeration."""
    NEW = "NEW"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELED = "CANCELED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class OrderSide(Enum):
    """Order side enumeration."""
    BUY = "BUY"
    SELL = "SELL"


class OrderType(Enum):
    """Order type enumeration."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_MARKET = "STOP_MARKET"
    TAKE_PROFIT = "TAKE_PROFIT"
    TAKE_PROFIT_MARKET = "TAKE_PROFIT_MARKET"


@dataclass
class OrderResponse:
    """
    Standardized order response.
    
    Attributes:
        order_id: Unique order identifier
        symbol: Trading pair symbol
        side: Order side (BUY/SELL)
        order_type: Type of order
        quantity: Order quantity
        price: Order price (None for market orders)
        executed_qty: Quantity that has been executed
        executed_price: Average execution price
        status: Current order status
        timestamp: Order timestamp
    """
    order_id: int
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float]
    executed_qty: float
    executed_price: Optional[float]
    status: OrderStatus
    timestamp: int
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary.
        
        Returns:
            Dictionary representation of order response
        """
        return {
            'orderId': self.order_id,
            'symbol': self.symbol,
            'side': self.side.value,
            'type': self.order_type.value,
            'quantity': self.quantity,
            'price': self.price,
            'executedQty': self.executed_qty,
            'executedPrice': self.executed_price,
            'status': self.status.value,
            'timestamp': self.timestamp
        }
    
    @classmethod
    def from_binance_response(cls, response: Dict[str, Any]) -> 'OrderResponse':
        """
        Create OrderResponse from Binance API response.
        
        Args:
            response: Raw response from Binance API
            
        Returns:
            OrderResponse instance
        """
        return cls(
            order_id=response['orderId'],
            symbol=response['symbol'],
            side=OrderSide(response['side']),
            order_type=OrderType(response['type']),
            quantity=float(response['origQty']),
            price=float(response['price']) if response.get('price') else None,
            executed_qty=float(response.get('executedQty', 0)),
            executed_price=float(response['avgPrice']) if response.get('avgPrice') else None,
            status=OrderStatus(response['status']),
            timestamp=response['updateTime']
        )


@dataclass
class LotSizeFilter:
    """
    LOT_SIZE filter for quantity validation.
    
    Attributes:
        min_qty: Minimum order quantity
        max_qty: Maximum order quantity
        step_size: Quantity increment step
    """
    min_qty: float
    max_qty: float
    step_size: float


@dataclass
class PriceFilter:
    """
    PRICE_FILTER for price validation.
    
    Attributes:
        min_price: Minimum order price
        max_price: Maximum order price
        tick_size: Price increment step
    """
    min_price: float
    max_price: float
    tick_size: float


@dataclass
class SymbolInfo:
    """
    Trading symbol information.
    
    Attributes:
        symbol: Trading pair symbol
        base_asset: Base asset (e.g., BTC)
        quote_asset: Quote asset (e.g., USDT)
        lot_size_filter: Quantity constraints
        price_filter: Price constraints
    """
    symbol: str
    base_asset: str
    quote_asset: str
    lot_size_filter: LotSizeFilter
    price_filter: PriceFilter
    
    @staticmethod
    def from_exchange_info(data: Dict[str, Any]) -> 'SymbolInfo':
        """
        Parse symbol info from Binance exchange info.
        
        Args:
            data: Symbol data from exchange info
            
        Returns:
            SymbolInfo instance
        """
        # Extract filters
        lot_size_filter = None
        price_filter = None
        
        for f in data.get('filters', []):
            if f['filterType'] == 'LOT_SIZE':
                lot_size_filter = LotSizeFilter(
                    min_qty=float(f['minQty']),
                    max_qty=float(f['maxQty']),
                    step_size=float(f['stepSize'])
                )
            elif f['filterType'] == 'PRICE_FILTER':
                price_filter = PriceFilter(
                    min_price=float(f['minPrice']),
                    max_price=float(f['maxPrice']),
                    tick_size=float(f['tickSize'])
                )
        
        return SymbolInfo(
            symbol=data['symbol'],
            base_asset=data['baseAsset'],
            quote_asset=data['quoteAsset'],
            lot_size_filter=lot_size_filter,
            price_filter=price_filter
        )


@dataclass
class TWAPExecution:
    """
    TWAP strategy execution record.
    
    Attributes:
        symbol: Trading pair symbol
        side: Order side
        total_quantity: Total quantity to execute
        duration_minutes: Execution duration
        interval_seconds: Interval between chunks
        chunks: List of chunk sizes
        executions: List of executed orders
        average_price: Volume-weighted average price
        total_executed: Total quantity executed
        status: Execution status
    """
    symbol: str
    side: OrderSide
    total_quantity: float
    duration_minutes: int
    interval_seconds: int
    chunks: List[float] = field(default_factory=list)
    executions: List[OrderResponse] = field(default_factory=list)
    average_price: float = 0.0
    total_executed: float = 0.0
    status: str = 'PENDING'  # PENDING, RUNNING, COMPLETED, PAUSED, FAILED


@dataclass
class GridLevel:
    """
    Single grid level.
    
    Attributes:
        price: Grid level price
        order_id: Order ID at this level (None if no order)
        side: Order side at this level
        quantity: Order quantity
        filled: Whether order has been filled
    """
    price: float
    order_id: Optional[int]
    side: OrderSide
    quantity: float
    filled: bool = False


@dataclass
class GridExecution:
    """
    Grid strategy execution record.
    
    Attributes:
        symbol: Trading pair symbol
        lower_bound: Lower price bound
        upper_bound: Upper price bound
        grid_levels: List of grid levels
        quantity_per_grid: Quantity per grid order
        total_profit: Accumulated profit
        completed_cycles: Number of completed buy-sell cycles
        status: Execution status
    """
    symbol: str
    lower_bound: float
    upper_bound: float
    grid_levels: List[GridLevel] = field(default_factory=list)
    quantity_per_grid: float = 0.0
    total_profit: float = 0.0
    completed_cycles: int = 0
    status: str = 'STOPPED'  # STOPPED, RUNNING
