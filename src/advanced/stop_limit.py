"""
Stop-limit order implementation for the Binance Futures Trading Bot.

This module provides stop-limit order execution for stop-loss and breakout strategies.
"""

import sys
import argparse
from typing import Dict, Any
from ..orders.base_order import BaseOrder
from ..client import BinanceClientWrapper
from ..validators import Validator
from ..config import Config
from ..exceptions import OrderExecutionError, ValidationError
from ..logger_config import get_logger


logger = get_logger(__name__)


class StopLimitOrder(BaseOrder):
    """
    Stop-limit order implementation.
    
    Triggers a limit order when stop price is reached.
    Used for stop-loss and breakout strategies.
    """
    
    def __init__(
        self,
        client: BinanceClientWrapper,
        validator: Validator,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float,
        limit_price: float
    ):
        """
        Initialize stop-limit order.
        
        Args:
            client: Binance client wrapper
            validator: Validator instance
            symbol: Trading pair symbol
            side: Order side (BUY or SELL)
            quantity: Order quantity
            stop_price: Activation trigger price
            limit_price: Execution price after trigger
        """
        super().__init__(client, validator, symbol, side, quantity)
        self.stop_price = stop_price
        self.limit_price = limit_price
        
        self.logger.debug(
            f"Stop-limit order initialized: stop={stop_price}, limit={limit_price}"
        )
    
    def validate(self) -> bool:
        """
        Validate stop-limit order parameters.
        
        Returns:
            True if validation passes
            
        Raises:
            ValidationError: If validation fails
        """
        logger.info("Validating stop-limit order parameters...")
        
        # Validate common parameters
        self._validate_common_parameters()
        
        # Validate prices
        self.stop_price = self.validator.validate_price(self.symbol, self.stop_price)
        self.limit_price = self.validator.validate_price(self.symbol, self.limit_price)
        
        # Get current market price
        try:
            ticker = self.client.client.futures_symbol_ticker(symbol=self.symbol)
            current_price = float(ticker['price'])
            
            logger.info(f"Current market price: {current_price}")
            
            # Validate price relationships based on side
            if self.side == 'BUY':
                # For BUY stop-limit: stop_price should be >= current_price (breakout)
                if self.stop_price < current_price:
                    raise ValidationError(
                        f"For BUY stop-limit, stop price ({self.stop_price}) must be >= "
                        f"current price ({current_price})",
                        parameter="stop_price"
                    )
                logger.debug("BUY stop-limit price relationship validated")
                
            elif self.side == 'SELL':
                # For SELL stop-limit: stop_price should be <= current_price (stop-loss)
                if self.stop_price > current_price:
                    raise ValidationError(
                        f"For SELL stop-limit, stop price ({self.stop_price}) must be <= "
                        f"current price ({current_price})",
                        parameter="stop_price"
                    )
                logger.debug("SELL stop-limit price relationship validated")
            
        except ValidationError:
            raise
        except Exception as e:
            logger.warning(f"Could not verify price relationships: {str(e)}")
        
        # Calculate required USDT (use limit price for estimation)
        required_usdt = self.calculate_notional(self.limit_price)
        logger.info(f"Estimated order value: {required_usdt:.2f} USDT")
        
        # Check balance
        self.check_margin(required_usdt)
        
        logger.info("Stop-limit order validation successful")
        return True
    
    def execute(self) -> Dict[str, Any]:
        """
        Execute stop-limit order.
        
        Returns:
            Order response dictionary
            
        Raises:
            OrderExecutionError: If execution fails
        """
        try:
            logger.info(
                f"Executing STOP-LIMIT order: {self.side} {self.quantity} {self.symbol} "
                f"stop={self.stop_price}, limit={self.limit_price}"
            )
            
            # Log order details
            self.log_order_details(
                order_type='STOP',
                stop_price=self.stop_price,
                limit_price=self.limit_price
            )
            
            # Place stop-limit order
            response = self.client.place_order(
                symbol=self.symbol,
                side=self.side,
                order_type='STOP',
                quantity=self.quantity,
                price=self.limit_price,
                stopPrice=self.stop_price,
                timeInForce='GTC'
            )
            
            logger.debug(f"Stop-limit response: {response}")
            
            # STOP orders use 'algoId' instead of 'orderId'
            order_id = response.get('algoId') or response.get('orderId')
            
            # Log execution result
            self.log_execution_result(
                order_id=order_id,
                status=response.get('algoStatus') or response.get('status', 'NEW'),
                executed_qty=float(response.get('executedQty', 0)),
                executed_price=float(response.get('avgPrice', 0)) if response.get('avgPrice') else None
            )
            
            logger.info(
                f"Stop-limit order placed. Will trigger when price reaches {self.stop_price}"
            )
            
            # Format response for STOP orders (use algoId)
            formatted_response = {
                'orderId': response.get('algoId') or response.get('orderId'),
                'symbol': response.get('symbol', self.symbol),
                'side': response.get('side', self.side),
                'type': response.get('orderType') or response.get('type', 'STOP'),
                'quantity': float(response.get('quantity', self.quantity)),
                'price': float(response.get('price', self.limit_price)),
                'stopPrice': float(response.get('triggerPrice', self.stop_price)),
                'status': response.get('algoStatus') or response.get('status', 'NEW'),
                'timeInForce': response.get('timeInForce', 'GTC')
            }
            
            return formatted_response
            
        except Exception as e:
            error_msg = f"Stop-limit order execution failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise OrderExecutionError(
                error_msg,
                order_details={
                    'symbol': self.symbol,
                    'side': self.side,
                    'quantity': self.quantity,
                    'stop_price': self.stop_price,
                    'limit_price': self.limit_price,
                    'type': 'STOP'
                }
            )


def main():
    """
    CLI entry point for stop-limit orders.
    
    Usage:
        # Stop-loss (SELL when price drops to 44000, execute at 43900)
        python -m src.advanced.stop_limit BTCUSDT SELL 0.01 44000 43900
        
        # Buy breakout (BUY when price rises to 46000, execute at 46100)
        python -m src.advanced.stop_limit BTCUSDT BUY 0.01 46000 46100
    """
    parser = argparse.ArgumentParser(
        description='Execute a stop-limit order on Binance Futures'
    )
    parser.add_argument('symbol', type=str, help='Trading pair symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, help='Order side (BUY or SELL)')
    parser.add_argument('quantity', type=float, help='Order quantity')
    parser.add_argument('stop_price', type=float, help='Stop price (trigger price)')
    parser.add_argument('limit_price', type=float, help='Limit price (execution price)')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        Config.load_env()
        Config.validate_config()
        
        # Initialize client and validator
        client = BinanceClientWrapper()
        validator = Validator(client)
        
        # Create and execute stop-limit order
        order = StopLimitOrder(
            client=client,
            validator=validator,
            symbol=args.symbol,
            side=args.side,
            quantity=args.quantity,
            stop_price=args.stop_price,
            limit_price=args.limit_price
        )
        
        # Validate
        order.validate()
        
        # Execute
        result = order.execute()
        
        # Print success message
        print("\n" + "="*60)
        print("✓ STOP-LIMIT ORDER PLACED SUCCESSFULLY")
        print("="*60)
        print(f"Order ID: {result.get('orderId', 'N/A')}")
        print(f"Symbol: {result.get('symbol', args.symbol)}")
        print(f"Side: {result.get('side', args.side)}")
        print(f"Type: {result.get('type', 'STOP')}")
        print(f"Quantity: {result.get('quantity', args.quantity)}")
        print(f"Stop Price: {args.stop_price}")
        print(f"Limit Price: {args.limit_price}")
        print(f"Status: {result.get('status', 'NEW')}")
        
        print("\n📌 Order is now active and will trigger when:")
        if args.side.upper() == 'SELL':
            print(f"   Price drops to {args.stop_price} (Stop-Loss)")
        else:
            print(f"   Price rises to {args.stop_price} (Buy Breakout)")
        print(f"   Then execute at limit price: {args.limit_price}")
        
        print("="*60 + "\n")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")
        logger.error(f"Stop-limit order failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
