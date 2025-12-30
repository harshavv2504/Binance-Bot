"""
Limit order implementation for the Binance Futures Trading Bot.

This module provides limit order execution at specified prices.
"""

import sys
import argparse
from typing import Dict, Any
from .base_order import BaseOrder
from ..client import BinanceClientWrapper
from ..validators import Validator
from ..config import Config
from ..exceptions import OrderExecutionError
from ..logger_config import get_logger


logger = get_logger(__name__)


class LimitOrder(BaseOrder):
    """
    Limit order implementation.
    
    Places order at specific price, executed only when market reaches that price.
    """
    
    def __init__(
        self,
        client: BinanceClientWrapper,
        validator: Validator,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = "GTC"
    ):
        """
        Initialize limit order.
        
        Args:
            client: Binance client wrapper
            validator: Validator instance
            symbol: Trading pair symbol
            side: Order side (BUY or SELL)
            quantity: Order quantity
            price: Limit price
            time_in_force: Time in force (GTC, IOC, FOK)
        """
        super().__init__(client, validator, symbol, side, quantity)
        self.price = price
        self.time_in_force = time_in_force.upper()
        
        self.logger.debug(f"Limit order initialized with price={price}, tif={time_in_force}")
    
    def validate(self) -> bool:
        """
        Validate limit order parameters.
        
        Returns:
            True if validation passes
            
        Raises:
            ValidationError: If validation fails
        """
        logger.info("Validating limit order parameters...")
        
        # Validate common parameters
        self._validate_common_parameters()
        
        # Validate price
        self.price = self.validator.validate_price(self.symbol, self.price)
        
        # Validate time in force
        valid_tif = ['GTC', 'IOC', 'FOK']
        if self.time_in_force not in valid_tif:
            from ..exceptions import ValidationError
            raise ValidationError(
                f"Invalid time_in_force '{self.time_in_force}'. Must be one of: {valid_tif}",
                parameter="time_in_force"
            )
        
        # Check price deviation from market
        deviation = self.validator.check_price_deviation(self.symbol, self.price, threshold=0.05)
        
        if deviation > 0.05:
            logger.warning(
                f"⚠️  Limit price {self.price} is {deviation*100:.2f}% away from market price"
            )
        
        # Calculate required USDT
        required_usdt = self.calculate_notional(self.price)
        logger.info(f"Order value: {required_usdt:.2f} USDT")
        
        # Check balance
        self.check_margin(required_usdt)
        
        logger.info("Limit order validation successful")
        return True
    
    def execute(self) -> Dict[str, Any]:
        """
        Execute limit order.
        
        Returns:
            Order response dictionary
            
        Raises:
            OrderExecutionError: If execution fails
        """
        try:
            logger.info(
                f"Executing LIMIT order: {self.side} {self.quantity} {self.symbol} @ {self.price}"
            )
            
            # Log order details
            self.log_order_details(
                order_type='LIMIT',
                price=self.price,
                time_in_force=self.time_in_force
            )
            
            # Place limit order
            response = self.client.place_order(
                symbol=self.symbol,
                side=self.side,
                order_type='LIMIT',
                quantity=self.quantity,
                price=self.price,
                timeInForce=self.time_in_force
            )
            
            # Log execution result
            self.log_execution_result(
                order_id=response['orderId'],
                status=response['status'],
                executed_qty=float(response.get('executedQty', 0)),
                executed_price=float(response.get('avgPrice', 0)) if response.get('avgPrice') else None
            )
            
            # Format and return response
            return self.format_response(response)
            
        except Exception as e:
            error_msg = f"Limit order execution failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise OrderExecutionError(
                error_msg,
                order_details={
                    'symbol': self.symbol,
                    'side': self.side,
                    'quantity': self.quantity,
                    'price': self.price,
                    'type': 'LIMIT',
                    'timeInForce': self.time_in_force
                }
            )
    
    def check_status(self, order_id: int) -> Dict[str, Any]:
        """
        Check order status.
        
        Args:
            order_id: Order ID to check
            
        Returns:
            Order status dictionary
        """
        logger.info(f"Checking status of limit order {order_id}")
        return self.client.get_order_status(self.symbol, order_id)
    
    def cancel(self, order_id: int) -> Dict[str, Any]:
        """
        Cancel limit order.
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            Cancellation response dictionary
        """
        logger.info(f"Cancelling limit order {order_id}")
        return self.client.cancel_order(self.symbol, order_id)


def main():
    """
    CLI entry point for limit orders.
    
    Usage:
        python -m src.orders.limit_orders BTCUSDT BUY 0.01 44000.00
        python -m src.orders.limit_orders BTCUSDT SELL 0.01 46000.00 IOC
    """
    parser = argparse.ArgumentParser(
        description='Execute a limit order on Binance Futures'
    )
    parser.add_argument('symbol', type=str, help='Trading pair symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, help='Order side (BUY or SELL)')
    parser.add_argument('quantity', type=float, help='Order quantity')
    parser.add_argument('price', type=float, help='Limit price')
    parser.add_argument(
        'time_in_force',
        type=str,
        nargs='?',
        default='GTC',
        help='Time in force (GTC, IOC, FOK). Default: GTC'
    )
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        Config.load_env()
        Config.validate_config()
        
        # Initialize client and validator
        client = BinanceClientWrapper()
        validator = Validator(client)
        
        # Create and execute limit order
        order = LimitOrder(
            client=client,
            validator=validator,
            symbol=args.symbol,
            side=args.side,
            quantity=args.quantity,
            price=args.price,
            time_in_force=args.time_in_force
        )
        
        # Validate
        order.validate()
        
        # Execute
        result = order.execute()
        
        # Print success message
        print("\n" + "="*60)
        print("✓ LIMIT ORDER PLACED SUCCESSFULLY")
        print("="*60)
        print(f"Order ID: {result['orderId']}")
        print(f"Symbol: {result['symbol']}")
        print(f"Side: {result['side']}")
        print(f"Type: {result['type']}")
        print(f"Quantity: {result['quantity']}")
        print(f"Price: {result['price']}")
        print(f"Status: {result['status']}")
        
        if result['status'] == 'NEW':
            print("\n📌 Order is now open and waiting to be filled")
            print(f"   Use order ID {result['orderId']} to check status or cancel")
        elif result['status'] == 'FILLED':
            print(f"\n✓ Order filled immediately!")
            if result.get('executedPrice'):
                print(f"   Executed Price: {result['executedPrice']}")
                total = float(result['executedQty']) * float(result['executedPrice'])
                print(f"   Total: {total:.2f} USDT")
        
        print("="*60 + "\n")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")
        logger.error(f"Limit order failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
