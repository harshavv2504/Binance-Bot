"""
Market order implementation for the Binance Futures Trading Bot.

This module provides market order execution with immediate execution
at current market price.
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


class MarketOrder(BaseOrder):
    """
    Market order implementation.
    
    Executes immediate buy/sell at current market price.
    """
    
    def validate(self) -> bool:
        """
        Validate market order parameters.
        
        Returns:
            True if validation passes
            
        Raises:
            ValidationError: If validation fails
            InsufficientBalanceError: If balance is insufficient
        """
        logger.info("Validating market order parameters...")
        
        # Validate common parameters (symbol, side, quantity)
        self._validate_common_parameters()
        
        # Get current market price for balance check
        try:
            ticker = self.client.client.futures_symbol_ticker(symbol=self.symbol)
            current_price = float(ticker['price'])
            
            logger.info(f"Current market price for {self.symbol}: {current_price}")
            
            # Calculate required USDT
            required_usdt = self.calculate_notional(current_price)
            
            logger.info(f"Estimated cost: {required_usdt:.2f} USDT")
            
            # Check balance
            self.check_margin(required_usdt)
            
        except Exception as e:
            logger.warning(f"Could not verify balance: {str(e)}")
            # Continue anyway - Binance will reject if insufficient
        
        logger.info("Market order validation successful")
        return True
    
    def execute(self) -> Dict[str, Any]:
        """
        Execute market order.
        
        Returns:
            Order response dictionary
            
        Raises:
            OrderExecutionError: If execution fails
        """
        try:
            logger.info(f"Executing MARKET order: {self.side} {self.quantity} {self.symbol}")
            
            # Log order details
            self.log_order_details(order_type='MARKET')
            
            # Place market order
            response = self.client.place_order(
                symbol=self.symbol,
                side=self.side,
                order_type='MARKET',
                quantity=self.quantity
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
            error_msg = f"Market order execution failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise OrderExecutionError(
                error_msg,
                order_details={
                    'symbol': self.symbol,
                    'side': self.side,
                    'quantity': self.quantity,
                    'type': 'MARKET'
                }
            )


def main():
    """
    CLI entry point for market orders.
    
    Usage:
        python -m src.orders.market_orders BTCUSDT BUY 0.01
    """
    parser = argparse.ArgumentParser(
        description='Execute a market order on Binance Futures'
    )
    parser.add_argument('symbol', type=str, help='Trading pair symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, help='Order side (BUY or SELL)')
    parser.add_argument('quantity', type=float, help='Order quantity')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        Config.load_env()
        Config.validate_config()
        
        # Initialize client and validator
        client = BinanceClientWrapper()
        validator = Validator(client)
        
        # Create and execute market order
        order = MarketOrder(
            client=client,
            validator=validator,
            symbol=args.symbol,
            side=args.side,
            quantity=args.quantity
        )
        
        # Validate
        order.validate()
        
        # Execute
        result = order.execute()
        
        # Print success message
        print("\n" + "="*60)
        print("✓ ORDER EXECUTED SUCCESSFULLY")
        print("="*60)
        print(f"Order ID: {result['orderId']}")
        print(f"Symbol: {result['symbol']}")
        print(f"Side: {result['side']}")
        print(f"Type: {result['type']}")
        print(f"Quantity: {result['quantity']}")
        print(f"Executed Qty: {result['executedQty']}")
        if result.get('executedPrice'):
            print(f"Executed Price: {result['executedPrice']}")
            total = float(result['executedQty']) * float(result['executedPrice'])
            print(f"Total: {total:.2f} USDT")
        print(f"Status: {result['status']}")
        print("="*60 + "\n")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")
        logger.error(f"Market order failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
