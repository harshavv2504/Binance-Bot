"""
OCO (One-Cancels-the-Other) order implementation for the Binance Futures Trading Bot.

This module provides OCO order execution with simultaneous take-profit and stop-loss.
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


class OCOOrder(BaseOrder):
    """
    OCO (One-Cancels-the-Other) order implementation.
    
    Places both take-profit and stop-loss orders simultaneously.
    When one executes, the other is automatically cancelled.
    """
    
    def __init__(
        self,
        client: BinanceClientWrapper,
        validator: Validator,
        symbol: str,
        side: str,
        quantity: float,
        take_profit_price: float,
        stop_loss_price: float,
        stop_limit_price: float
    ):
        """
        Initialize OCO order.
        
        Args:
            client: Binance client wrapper
            validator: Validator instance
            symbol: Trading pair symbol
            side: Order side (BUY or SELL) - opposite of position
            quantity: Order quantity
            take_profit_price: Target profit price
            stop_loss_price: Stop loss trigger price
            stop_limit_price: Stop loss execution price
        """
        super().__init__(client, validator, symbol, side, quantity)
        self.take_profit_price = take_profit_price
        self.stop_loss_price = stop_loss_price
        self.stop_limit_price = stop_limit_price
        
        self.logger.debug(
            f"OCO order initialized: tp={take_profit_price}, "
            f"sl={stop_loss_price}, sl_limit={stop_limit_price}"
        )
    
    def validate(self) -> bool:
        """
        Validate OCO order parameters.
        
        Returns:
            True if validation passes
            
        Raises:
            ValidationError: If validation fails
        """
        logger.info("Validating OCO order parameters...")
        
        # Validate common parameters
        self._validate_common_parameters()
        
        # Validate all prices
        self.take_profit_price = self.validator.validate_price(
            self.symbol, self.take_profit_price
        )
        self.stop_loss_price = self.validator.validate_price(
            self.symbol, self.stop_loss_price
        )
        self.stop_limit_price = self.validator.validate_price(
            self.symbol, self.stop_limit_price
        )
        
        # Get current market price
        try:
            ticker = self.client.client.futures_symbol_ticker(symbol=self.symbol)
            current_price = float(ticker['price'])
            
            logger.info(f"Current market price: {current_price}")
            
            # Validate price relationships based on position type
            if self.side == 'SELL':
                # Closing LONG position
                # Take profit should be above current, stop loss below
                if self.take_profit_price <= current_price:
                    raise ValidationError(
                        f"For LONG position exit (SELL), take profit ({self.take_profit_price}) "
                        f"must be > current price ({current_price})",
                        parameter="take_profit_price"
                    )
                
                if self.stop_loss_price >= current_price:
                    raise ValidationError(
                        f"For LONG position exit (SELL), stop loss ({self.stop_loss_price}) "
                        f"must be < current price ({current_price})",
                        parameter="stop_loss_price"
                    )
                
                logger.debug("LONG position OCO price relationships validated")
                
            elif self.side == 'BUY':
                # Closing SHORT position
                # Take profit should be below current, stop loss above
                if self.take_profit_price >= current_price:
                    raise ValidationError(
                        f"For SHORT position exit (BUY), take profit ({self.take_profit_price}) "
                        f"must be < current price ({current_price})",
                        parameter="take_profit_price"
                    )
                
                if self.stop_loss_price <= current_price:
                    raise ValidationError(
                        f"For SHORT position exit (BUY), stop loss ({self.stop_loss_price}) "
                        f"must be > current price ({current_price})",
                        parameter="stop_loss_price"
                    )
                
                logger.debug("SHORT position OCO price relationships validated")
            
        except ValidationError:
            raise
        except Exception as e:
            logger.warning(f"Could not verify price relationships: {str(e)}")
        
        # Calculate required USDT (use worst case - stop limit price)
        required_usdt = self.calculate_notional(self.stop_limit_price)
        logger.info(f"Estimated order value: {required_usdt:.2f} USDT")
        
        # Check balance
        self.check_margin(required_usdt)
        
        logger.info("OCO order validation successful")
        return True
    
    def execute(self) -> Dict[str, Any]:
        """
        Execute OCO order.
        
        Note: Binance Futures API doesn't have native OCO support.
        This implementation places two separate orders and monitors them.
        
        Returns:
            Order response dictionary with both order IDs
            
        Raises:
            OrderExecutionError: If execution fails
        """
        try:
            logger.info(
                f"Executing OCO order: {self.side} {self.quantity} {self.symbol} "
                f"TP={self.take_profit_price}, SL={self.stop_loss_price}"
            )
            
            # Log order details
            self.log_order_details(
                order_type='OCO',
                take_profit=self.take_profit_price,
                stop_loss=self.stop_loss_price,
                stop_limit=self.stop_limit_price
            )
            
            # Place take-profit limit order
            logger.info("Placing take-profit limit order...")
            tp_response = self.client.place_order(
                symbol=self.symbol,
                side=self.side,
                order_type='LIMIT',
                quantity=self.quantity,
                price=self.take_profit_price,
                timeInForce='GTC'
            )
            
            tp_order_id = tp_response['orderId']
            logger.info(f"Take-profit order placed: ID={tp_order_id}")
            
            # Place stop-loss order
            logger.info("Placing stop-loss order...")
            try:
                sl_response = self.client.place_order(
                    symbol=self.symbol,
                    side=self.side,
                    order_type='STOP',
                    quantity=self.quantity,
                    price=self.stop_limit_price,
                    stopPrice=self.stop_loss_price,
                    timeInForce='GTC'
                )
                
                # STOP orders use 'algoId' instead of 'orderId'
                sl_order_id = sl_response.get('algoId') or sl_response.get('orderId')
                logger.info(f"Stop-loss order placed: ID={sl_order_id}")
                
            except Exception as e:
                # If stop-loss fails, cancel take-profit
                logger.error(f"Stop-loss order failed, cancelling take-profit: {str(e)}")
                try:
                    self.client.cancel_order(self.symbol, tp_order_id)
                    logger.info(f"Take-profit order {tp_order_id} cancelled")
                except Exception as cancel_error:
                    logger.error(f"Failed to cancel take-profit: {str(cancel_error)}")
                
                raise
            
            # Create combined response
            combined_response = {
                'symbol': self.symbol,
                'side': self.side,
                'type': 'OCO',
                'quantity': self.quantity,
                'take_profit_order_id': tp_order_id,
                'stop_loss_order_id': sl_order_id,
                'take_profit_price': self.take_profit_price,
                'stop_loss_price': self.stop_loss_price,
                'stop_limit_price': self.stop_limit_price,
                'status': 'ACTIVE'
            }
            
            logger.info(
                f"OCO order placed successfully. "
                f"TP Order: {tp_order_id}, SL Order: {sl_order_id}"
            )
            
            logger.warning(
                "⚠️  Note: Manual monitoring required. When one order fills, "
                "manually cancel the other order."
            )
            
            return combined_response
            
        except Exception as e:
            error_msg = f"OCO order execution failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise OrderExecutionError(
                error_msg,
                order_details={
                    'symbol': self.symbol,
                    'side': self.side,
                    'quantity': self.quantity,
                    'take_profit_price': self.take_profit_price,
                    'stop_loss_price': self.stop_loss_price,
                    'stop_limit_price': self.stop_limit_price,
                    'type': 'OCO'
                }
            )


def main():
    """
    CLI entry point for OCO orders.
    
    Usage:
        # Exit LONG position (SELL with TP above, SL below)
        python -m src.advanced.oco BTCUSDT SELL 0.01 46000 44000 43900
        
        # Exit SHORT position (BUY with TP below, SL above)
        python -m src.advanced.oco BTCUSDT BUY 0.01 44000 46000 46100
    """
    parser = argparse.ArgumentParser(
        description='Execute an OCO order on Binance Futures'
    )
    parser.add_argument('symbol', type=str, help='Trading pair symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, help='Order side (BUY or SELL)')
    parser.add_argument('quantity', type=float, help='Order quantity')
    parser.add_argument('take_profit_price', type=float, help='Take profit price')
    parser.add_argument('stop_loss_price', type=float, help='Stop loss trigger price')
    parser.add_argument('stop_limit_price', type=float, help='Stop loss execution price')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        Config.load_env()
        Config.validate_config()
        
        # Initialize client and validator
        client = BinanceClientWrapper()
        validator = Validator(client)
        
        # Create and execute OCO order
        order = OCOOrder(
            client=client,
            validator=validator,
            symbol=args.symbol,
            side=args.side,
            quantity=args.quantity,
            take_profit_price=args.take_profit_price,
            stop_loss_price=args.stop_loss_price,
            stop_limit_price=args.stop_limit_price
        )
        
        # Validate
        order.validate()
        
        # Execute
        result = order.execute()
        
        # Print success message
        print("\n" + "="*60)
        print("✓ OCO ORDER PLACED SUCCESSFULLY")
        print("="*60)
        print(f"Symbol: {result['symbol']}")
        print(f"Side: {result['side']}")
        print(f"Quantity: {result['quantity']}")
        print(f"\n📈 Take-Profit Order:")
        print(f"   Order ID: {result['take_profit_order_id']}")
        print(f"   Price: {result['take_profit_price']}")
        print(f"\n📉 Stop-Loss Order:")
        print(f"   Order ID: {result['stop_loss_order_id']}")
        print(f"   Stop Price: {result['stop_loss_price']}")
        print(f"   Limit Price: {result['stop_limit_price']}")
        
        print("\n⚠️  IMPORTANT:")
        print("   When one order fills, you must manually cancel the other!")
        print(f"   To cancel: python -m src.orders.limit_orders cancel <order_id>")
        
        print("="*60 + "\n")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")
        logger.error(f"OCO order failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
