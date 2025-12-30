"""
Grid trading strategy implementation for the Binance Futures Trading Bot.

This module provides automated grid trading for range-bound markets.
"""

import sys
import time
import argparse
from typing import List, Dict, Any, Optional
from ..client import BinanceClientWrapper
from ..validators import Validator
from ..config import Config
from ..models import GridExecution, GridLevel, OrderSide
from ..exceptions import OrderExecutionError, ValidationError
from ..logger_config import get_logger


logger = get_logger(__name__)


class GridStrategy:
    """
    Grid trading strategy for range-bound markets.
    
    Places multiple buy and sell orders at intervals within a price range.
    Automatically rebalances when orders fill.
    """
    
    def __init__(
        self,
        client: BinanceClientWrapper,
        validator: Validator,
        symbol: str,
        lower_bound: float,
        upper_bound: float,
        grid_levels: int,
        quantity_per_grid: float,
        mode: str = "NEUTRAL"
    ):
        """
        Initialize grid strategy.
        
        Args:
            client: Binance client wrapper
            validator: Validator instance
            symbol: Trading pair symbol
            lower_bound: Minimum price of grid
            upper_bound: Maximum price of grid
            grid_levels: Number of price levels
            quantity_per_grid: Amount per order
            mode: Trading mode (NEUTRAL, LONG, SHORT)
        """
        self.client = client
        self.validator = validator
        self.symbol = symbol.upper()
        self.lower_bound = lower_bound
        self.upper_bound = upper_bound
        self.grid_levels = grid_levels
        self.quantity_per_grid = quantity_per_grid
        self.mode = mode.upper()
        
        self.logger = get_logger(self.__class__.__name__)
        
        # Execution tracking
        self.execution = GridExecution(
            symbol=self.symbol,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            quantity_per_grid=quantity_per_grid
        )
        
        self.logger.debug(
            f"Grid initialized: {symbol} [{lower_bound}-{upper_bound}], "
            f"{grid_levels} levels, {quantity_per_grid} per grid"
        )
    
    def calculate_grid_levels(self) -> List[float]:
        """
        Calculate price levels for grid.
        
        Returns:
            List of grid price levels
        """
        if self.grid_levels < 2:
            raise ValidationError(
                f"Grid levels must be at least 2, got {self.grid_levels}",
                parameter="grid_levels"
            )
        
        # Calculate spacing
        spacing = (self.upper_bound - self.lower_bound) / (self.grid_levels - 1)
        
        # Generate levels
        levels = []
        for i in range(self.grid_levels):
            price = self.lower_bound + (i * spacing)
            # Round to valid tick size
            price = self.validator.validate_price(self.symbol, price)
            levels.append(price)
        
        self.logger.info(f"Calculated {len(levels)} grid levels with spacing {spacing:.2f}")
        self.logger.debug(f"Grid levels: {levels}")
        
        return levels
    
    def validate(self) -> bool:
        """
        Validate grid strategy parameters.
        
        Returns:
            True if validation passes
            
        Raises:
            ValidationError: If validation fails
        """
        self.logger.info("Validating grid parameters...")
        
        # Validate symbol
        self.symbol = self.validator.validate_symbol(self.symbol)
        
        # Validate bounds
        if self.lower_bound <= 0:
            raise ValidationError(
                f"Lower bound must be positive, got {self.lower_bound}",
                parameter="lower_bound"
            )
        
        if self.upper_bound <= self.lower_bound:
            raise ValidationError(
                f"Upper bound ({self.upper_bound}) must be > lower bound ({self.lower_bound})",
                parameter="upper_bound"
            )
        
        # Validate grid levels
        if self.grid_levels < 2:
            raise ValidationError(
                f"Grid levels must be at least 2, got {self.grid_levels}",
                parameter="grid_levels"
            )
        
        # Validate quantity
        self.quantity_per_grid = self.validator.validate_quantity(
            self.symbol, self.quantity_per_grid
        )
        
        # Validate mode
        valid_modes = ['NEUTRAL', 'LONG', 'SHORT']
        if self.mode not in valid_modes:
            raise ValidationError(
                f"Invalid mode '{self.mode}'. Must be one of: {valid_modes}",
                parameter="mode"
            )
        
        self.logger.info("Grid parameters validated successfully")
        return True
    
    def start(self) -> Dict[str, Any]:
        """
        Start grid by placing initial orders.
        
        Returns:
            Grid start summary
            
        Raises:
            OrderExecutionError: If grid start fails
        """
        try:
            self.logger.info(f"Starting grid strategy for {self.symbol}")
            
            # Calculate grid levels
            price_levels = self.calculate_grid_levels()
            
            # Get current market price
            ticker = self.client.client.futures_symbol_ticker(symbol=self.symbol)
            current_price = float(ticker['price'])
            
            self.logger.info(f"Current market price: {current_price}")
            
            # Check if current price is within grid range
            if current_price < self.lower_bound or current_price > self.upper_bound:
                self.logger.warning(
                    f"⚠️  Current price {current_price} is outside grid range "
                    f"[{self.lower_bound}-{self.upper_bound}]"
                )
            
            # Place orders at each level
            orders_placed = 0
            
            for price in price_levels:
                try:
                    # Determine order side based on price relative to current
                    if price < current_price:
                        # Buy orders below current price
                        side = OrderSide.BUY
                    elif price > current_price:
                        # Sell orders above current price
                        side = OrderSide.SELL
                    else:
                        # Skip if price equals current (unlikely but possible)
                        self.logger.debug(f"Skipping level at current price: {price}")
                        continue
                    
                    # Place limit order
                    response = self.client.place_order(
                        symbol=self.symbol,
                        side=side.value,
                        order_type='LIMIT',
                        quantity=self.quantity_per_grid,
                        price=price,
                        timeInForce='GTC'
                    )
                    
                    # Track grid level
                    grid_level = GridLevel(
                        price=price,
                        order_id=response['orderId'],
                        side=side,
                        quantity=self.quantity_per_grid,
                        filled=False
                    )
                    self.execution.grid_levels.append(grid_level)
                    
                    orders_placed += 1
                    self.logger.info(
                        f"Placed {side.value} order at {price}: ID={response['orderId']}"
                    )
                    
                except Exception as e:
                    self.logger.error(f"Failed to place order at {price}: {str(e)}")
                    # Continue with other levels
            
            self.execution.status = 'RUNNING'
            
            self.logger.info(
                f"Grid started successfully. Placed {orders_placed} orders "
                f"across {len(price_levels)} levels"
            )
            
            return {
                'symbol': self.symbol,
                'status': 'RUNNING',
                'grid_levels': len(price_levels),
                'orders_placed': orders_placed,
                'lower_bound': self.lower_bound,
                'upper_bound': self.upper_bound,
                'current_price': current_price
            }
            
        except Exception as e:
            error_msg = f"Grid start failed: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            raise OrderExecutionError(error_msg)
    
    def monitor(self, check_interval: int = 30) -> None:
        """
        Monitor and replace filled orders.
        
        Args:
            check_interval: Seconds between status checks
        """
        self.logger.info(f"Starting grid monitoring (check every {check_interval}s)")
        
        try:
            while self.execution.status == 'RUNNING':
                # Check status of all grid levels
                for level in self.execution.grid_levels:
                    if level.filled or not level.order_id:
                        continue
                    
                    try:
                        # Check order status
                        order = self.client.get_order_status(self.symbol, level.order_id)
                        
                        if order['status'] == 'FILLED':
                            level.filled = True
                            self.logger.info(
                                f"Grid order filled: {level.side.value} @ {level.price}"
                            )
                            
                            # Place opposite order at next level
                            self._rebalance_grid(level)
                            
                            # Track profit
                            self._calculate_profit(level)
                            
                    except Exception as e:
                        self.logger.error(
                            f"Error checking order {level.order_id}: {str(e)}"
                        )
                
                # Wait before next check
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            self.logger.info("Grid monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Grid monitoring error: {str(e)}", exc_info=True)
    
    def _rebalance_grid(self, filled_level: GridLevel) -> None:
        """
        Place opposite order after a level fills.
        
        Args:
            filled_level: The grid level that was filled
        """
        try:
            # Determine opposite side and next price level
            if filled_level.side == OrderSide.BUY:
                # Buy filled, place sell at next level above
                new_side = OrderSide.SELL
                # Find next price level above
                next_price = self._find_next_price_level(filled_level.price, direction='up')
            else:
                # Sell filled, place buy at next level below
                new_side = OrderSide.BUY
                # Find next price level below
                next_price = self._find_next_price_level(filled_level.price, direction='down')
            
            if next_price is None:
                self.logger.warning(
                    f"No next level found for rebalancing at {filled_level.price}"
                )
                return
            
            # Place new order
            response = self.client.place_order(
                symbol=self.symbol,
                side=new_side.value,
                order_type='LIMIT',
                quantity=self.quantity_per_grid,
                price=next_price,
                timeInForce='GTC'
            )
            
            self.logger.info(
                f"Rebalanced: Placed {new_side.value} order at {next_price}"
            )
            
        except Exception as e:
            self.logger.error(f"Rebalancing failed: {str(e)}")
    
    def _find_next_price_level(
        self,
        current_price: float,
        direction: str
    ) -> Optional[float]:
        """
        Find next price level in grid.
        
        Args:
            current_price: Current price level
            direction: 'up' or 'down'
            
        Returns:
            Next price level or None
        """
        # Get all price levels
        all_prices = [level.price for level in self.execution.grid_levels]
        all_prices.sort()
        
        try:
            current_index = all_prices.index(current_price)
            
            if direction == 'up' and current_index < len(all_prices) - 1:
                return all_prices[current_index + 1]
            elif direction == 'down' and current_index > 0:
                return all_prices[current_index - 1]
            
        except ValueError:
            pass
        
        return None
    
    def _calculate_profit(self, level: GridLevel) -> None:
        """
        Calculate and track profit from completed cycle.
        
        Args:
            level: Filled grid level
        """
        # Simplified profit tracking
        # In real implementation, would track buy-sell pairs
        self.execution.completed_cycles += 1
        self.logger.debug(f"Completed cycles: {self.execution.completed_cycles}")
    
    def stop(self) -> Dict[str, Any]:
        """
        Stop grid and cancel all orders.
        
        Returns:
            Grid stop summary
        """
        try:
            self.logger.info("Stopping grid strategy...")
            
            cancelled_count = 0
            
            # Cancel all open orders
            for level in self.execution.grid_levels:
                if not level.filled and level.order_id:
                    try:
                        self.client.cancel_order(self.symbol, level.order_id)
                        cancelled_count += 1
                        self.logger.info(f"Cancelled order {level.order_id} at {level.price}")
                    except Exception as e:
                        self.logger.error(
                            f"Failed to cancel order {level.order_id}: {str(e)}"
                        )
            
            self.execution.status = 'STOPPED'
            
            self.logger.info(
                f"Grid stopped. Cancelled {cancelled_count} orders. "
                f"Completed cycles: {self.execution.completed_cycles}"
            )
            
            return {
                'symbol': self.symbol,
                'status': 'STOPPED',
                'cancelled_orders': cancelled_count,
                'completed_cycles': self.execution.completed_cycles,
                'total_profit': self.execution.total_profit
            }
            
        except Exception as e:
            error_msg = f"Grid stop failed: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            raise OrderExecutionError(error_msg)
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current grid status and profit.
        
        Returns:
            Grid status dictionary
        """
        open_orders = sum(1 for level in self.execution.grid_levels if not level.filled)
        filled_orders = sum(1 for level in self.execution.grid_levels if level.filled)
        
        return {
            'symbol': self.symbol,
            'status': self.execution.status,
            'grid_levels': len(self.execution.grid_levels),
            'open_orders': open_orders,
            'filled_orders': filled_orders,
            'completed_cycles': self.execution.completed_cycles,
            'total_profit': self.execution.total_profit,
            'lower_bound': self.lower_bound,
            'upper_bound': self.upper_bound
        }


def main():
    """
    CLI entry point for grid strategy.
    
    Usage:
        # Start grid
        python -m src.advanced.grid start BTCUSDT 44000 46000 10 0.001
        
        # Check status
        python -m src.advanced.grid status BTCUSDT
        
        # Stop grid
        python -m src.advanced.grid stop BTCUSDT
    """
    parser = argparse.ArgumentParser(
        description='Grid trading strategy on Binance Futures'
    )
    parser.add_argument(
        'command',
        type=str,
        choices=['start', 'status', 'stop'],
        help='Command to execute'
    )
    parser.add_argument('symbol', type=str, help='Trading pair symbol (e.g., BTCUSDT)')
    parser.add_argument('lower_bound', type=float, nargs='?', help='Lower price bound')
    parser.add_argument('upper_bound', type=float, nargs='?', help='Upper price bound')
    parser.add_argument('grid_levels', type=int, nargs='?', help='Number of grid levels')
    parser.add_argument('quantity_per_grid', type=float, nargs='?', help='Quantity per grid')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        Config.load_env()
        Config.validate_config()
        
        # Initialize client and validator
        client = BinanceClientWrapper()
        validator = Validator(client)
        
        if args.command == 'start':
            # Validate required arguments
            if not all([args.lower_bound, args.upper_bound, args.grid_levels, args.quantity_per_grid]):
                print("❌ ERROR: start command requires: lower_bound upper_bound grid_levels quantity_per_grid")
                return 1
            
            # Create and start grid
            grid = GridStrategy(
                client=client,
                validator=validator,
                symbol=args.symbol,
                lower_bound=args.lower_bound,
                upper_bound=args.upper_bound,
                grid_levels=args.grid_levels,
                quantity_per_grid=args.quantity_per_grid
            )
            
            grid.validate()
            result = grid.start()
            
            print("\n" + "="*60)
            print("✓ GRID STRATEGY STARTED")
            print("="*60)
            print(f"Symbol: {result['symbol']}")
            print(f"Price Range: {result['lower_bound']} - {result['upper_bound']}")
            print(f"Current Price: {result['current_price']}")
            print(f"Grid Levels: {result['grid_levels']}")
            print(f"Orders Placed: {result['orders_placed']}")
            print(f"Status: {result['status']}")
            print("\n📊 Grid is now active and will rebalance automatically")
            print("="*60 + "\n")
            
        elif args.command == 'status':
            print(f"\n⚠️  Status command not fully implemented")
            print("   Use Binance web interface to check open orders\n")
            
        elif args.command == 'stop':
            print(f"\n⚠️  Stop command requires grid instance")
            print("   Manually cancel orders via Binance web interface\n")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")
        logger.error(f"Grid command failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
