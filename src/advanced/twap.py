"""
TWAP (Time-Weighted Average Price) strategy implementation.

This module provides TWAP execution to split large orders into smaller chunks
executed over time to reduce market impact.
"""

import sys
import time
import argparse
from typing import List, Dict, Any
from ..client import BinanceClientWrapper
from ..validators import Validator
from ..config import Config
from ..models import TWAPExecution, OrderSide, OrderResponse
from ..exceptions import OrderExecutionError, ValidationError
from ..logger_config import get_logger


logger = get_logger(__name__)


class TWAPStrategy:
    """
    TWAP (Time-Weighted Average Price) execution strategy.
    
    Splits large orders into smaller chunks executed at regular intervals
    to achieve better average prices and reduce market impact.
    """
    
    def __init__(
        self,
        client: BinanceClientWrapper,
        validator: Validator,
        symbol: str,
        side: str,
        total_quantity: float,
        duration_minutes: int,
        interval_seconds: int
    ):
        """
        Initialize TWAP strategy.
        
        Args:
            client: Binance client wrapper
            validator: Validator instance
            symbol: Trading pair symbol
            side: Order side (BUY or SELL)
            total_quantity: Total quantity to execute
            duration_minutes: Execution duration in minutes
            interval_seconds: Time between each chunk execution
        """
        self.client = client
        self.validator = validator
        self.symbol = symbol.upper()
        self.side = side.upper()
        self.total_quantity = total_quantity
        self.duration_minutes = duration_minutes
        self.interval_seconds = interval_seconds
        
        self.logger = get_logger(self.__class__.__name__)
        
        # Execution tracking
        self.execution = TWAPExecution(
            symbol=self.symbol,
            side=OrderSide(self.side),
            total_quantity=total_quantity,
            duration_minutes=duration_minutes,
            interval_seconds=interval_seconds
        )
        
        self.start_price: float = 0.0
        
        self.logger.debug(
            f"TWAP initialized: {total_quantity} {symbol} over {duration_minutes}min, "
            f"interval={interval_seconds}s"
        )
    
    def calculate_chunks(self) -> List[float]:
        """
        Calculate order chunks with proper rounding.
        
        Returns:
            List of chunk sizes
        """
        # Calculate number of intervals
        total_seconds = self.duration_minutes * 60
        num_chunks = total_seconds // self.interval_seconds
        
        if num_chunks == 0:
            num_chunks = 1
        
        # Calculate base chunk size
        chunk_size = self.total_quantity / num_chunks
        
        self.logger.debug(
            f"Calculated {num_chunks} chunks of ~{chunk_size} each"
        )
        
        # Round each chunk to valid lot size
        chunks = []
        remaining = self.total_quantity
        
        for i in range(num_chunks):
            if i == num_chunks - 1:
                # Last chunk gets remaining quantity
                chunk = remaining
            else:
                chunk = chunk_size
            
            # Round to valid lot size
            rounded_chunk = self.validator.validate_quantity(self.symbol, chunk)
            chunks.append(rounded_chunk)
            remaining -= rounded_chunk
        
        # Adjust if rounding caused issues
        if remaining > 0:
            chunks[-1] += remaining
            chunks[-1] = self.validator.validate_quantity(self.symbol, chunks[-1])
        
        self.logger.info(f"TWAP split into {len(chunks)} chunks: {chunks}")
        
        return chunks
    
    def validate(self) -> bool:
        """
        Validate TWAP strategy parameters.
        
        Returns:
            True if validation passes
            
        Raises:
            ValidationError: If validation fails
        """
        self.logger.info("Validating TWAP parameters...")
        
        # Validate symbol
        self.symbol = self.validator.validate_symbol(self.symbol)
        
        # Validate side
        self.side = self.validator.validate_side(self.side)
        
        # Validate total quantity
        if self.total_quantity <= 0:
            raise ValidationError(
                f"Total quantity must be positive, got {self.total_quantity}",
                parameter="total_quantity"
            )
        
        # Validate duration
        if self.duration_minutes <= 0:
            raise ValidationError(
                f"Duration must be positive, got {self.duration_minutes}",
                parameter="duration_minutes"
            )
        
        # Validate interval
        if self.interval_seconds <= 0:
            raise ValidationError(
                f"Interval must be positive, got {self.interval_seconds}",
                parameter="interval_seconds"
            )
        
        # Check that duration is reasonable for interval
        total_seconds = self.duration_minutes * 60
        if self.interval_seconds > total_seconds:
            raise ValidationError(
                f"Interval ({self.interval_seconds}s) cannot be longer than "
                f"duration ({total_seconds}s)",
                parameter="interval_seconds"
            )
        
        self.logger.info("TWAP parameters validated successfully")
        return True
    
    def should_pause(self, current_price: float) -> bool:
        """
        Check if price movement exceeds 2% threshold.
        
        Args:
            current_price: Current market price
            
        Returns:
            True if should pause execution
        """
        if self.start_price == 0:
            return False
        
        price_change = abs(current_price - self.start_price) / self.start_price
        
        if price_change > 0.02:  # 2% threshold
            self.logger.warning(
                f"⚠️  Price moved {price_change*100:.2f}% from start. "
                f"Start: {self.start_price}, Current: {current_price}"
            )
            return True
        
        return False
    
    def calculate_vwap(self) -> float:
        """
        Calculate volume-weighted average price.
        
        Returns:
            VWAP (Volume-Weighted Average Price)
        """
        if not self.execution.executions:
            return 0.0
        
        total_value = 0.0
        total_qty = 0.0
        
        for order in self.execution.executions:
            if order.executed_price and order.executed_qty > 0:
                total_value += order.executed_price * order.executed_qty
                total_qty += order.executed_qty
        
        if total_qty == 0:
            return 0.0
        
        vwap = total_value / total_qty
        self.logger.debug(f"Calculated VWAP: {vwap}")
        
        return vwap
    
    def execute(self) -> Dict[str, Any]:
        """
        Execute TWAP strategy with scheduled chunks.
        
        Returns:
            Execution summary dictionary
            
        Raises:
            OrderExecutionError: If execution fails
        """
        try:
            self.logger.info(
                f"Starting TWAP execution: {self.side} {self.total_quantity} {self.symbol} "
                f"over {self.duration_minutes} minutes"
            )
            
            # Calculate chunks
            chunks = self.calculate_chunks()
            self.execution.chunks = chunks
            self.execution.status = 'RUNNING'
            
            # Get starting price
            ticker = self.client.client.futures_symbol_ticker(symbol=self.symbol)
            self.start_price = float(ticker['price'])
            self.logger.info(f"Starting price: {self.start_price}")
            
            # Execute chunks
            for i, chunk in enumerate(chunks):
                self.logger.info(
                    f"Executing chunk {i+1}/{len(chunks)}: {chunk} {self.symbol}"
                )
                
                # Check balance before each chunk
                try:
                    ticker = self.client.client.futures_symbol_ticker(symbol=self.symbol)
                    current_price = float(ticker['price'])
                    required_usdt = chunk * current_price
                    self.validator.validate_balance(required_usdt)
                except Exception as e:
                    self.logger.error(f"Balance check failed: {str(e)}")
                    self.execution.status = 'FAILED'
                    raise
                
                # Check if should pause due to price movement
                if self.should_pause(current_price):
                    self.logger.warning("TWAP execution paused due to price movement")
                    self.execution.status = 'PAUSED'
                    break
                
                # Place market order for this chunk
                try:
                    response = self.client.place_order(
                        symbol=self.symbol,
                        side=self.side,
                        order_type='MARKET',
                        quantity=chunk
                    )
                    
                    # Create order response
                    order_response = OrderResponse.from_binance_response(response)
                    self.execution.executions.append(order_response)
                    self.execution.total_executed += order_response.executed_qty
                    
                    self.logger.info(
                        f"Chunk {i+1} executed: {order_response.executed_qty} @ "
                        f"{order_response.executed_price}"
                    )
                    
                except Exception as e:
                    self.logger.error(f"Chunk {i+1} execution failed: {str(e)}")
                    self.execution.status = 'FAILED'
                    raise
                
                # Wait for next interval (except for last chunk)
                if i < len(chunks) - 1:
                    self.logger.debug(f"Waiting {self.interval_seconds}s for next chunk...")
                    time.sleep(self.interval_seconds)
            
            # Calculate final VWAP
            self.execution.average_price = self.calculate_vwap()
            
            if self.execution.status == 'RUNNING':
                self.execution.status = 'COMPLETED'
            
            self.logger.info(
                f"TWAP execution {self.execution.status}. "
                f"Executed: {self.execution.total_executed}/{self.total_quantity}, "
                f"VWAP: {self.execution.average_price:.2f}"
            )
            
            # Return summary
            return {
                'symbol': self.symbol,
                'side': self.side,
                'total_quantity': self.total_quantity,
                'executed_quantity': self.execution.total_executed,
                'average_price': self.execution.average_price,
                'num_chunks': len(chunks),
                'num_executed': len(self.execution.executions),
                'status': self.execution.status
            }
            
        except Exception as e:
            error_msg = f"TWAP execution failed: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            self.execution.status = 'FAILED'
            raise OrderExecutionError(error_msg)


def main():
    """
    CLI entry point for TWAP strategy.
    
    Usage:
        # Buy 1.0 BTC over 30 minutes, one order every 60 seconds
        python -m src.advanced.twap BTCUSDT BUY 1.0 30 60
    """
    parser = argparse.ArgumentParser(
        description='Execute TWAP strategy on Binance Futures'
    )
    parser.add_argument('symbol', type=str, help='Trading pair symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, help='Order side (BUY or SELL)')
    parser.add_argument('total_quantity', type=float, help='Total quantity to execute')
    parser.add_argument('duration_minutes', type=int, help='Execution duration in minutes')
    parser.add_argument('interval_seconds', type=int, help='Interval between chunks in seconds')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        Config.load_env()
        Config.validate_config()
        
        # Initialize client and validator
        client = BinanceClientWrapper()
        validator = Validator(client)
        
        # Create TWAP strategy
        twap = TWAPStrategy(
            client=client,
            validator=validator,
            symbol=args.symbol,
            side=args.side,
            total_quantity=args.total_quantity,
            duration_minutes=args.duration_minutes,
            interval_seconds=args.interval_seconds
        )
        
        # Validate
        twap.validate()
        
        print("\n" + "="*60)
        print("🚀 STARTING TWAP EXECUTION")
        print("="*60)
        print(f"Symbol: {args.symbol}")
        print(f"Side: {args.side}")
        print(f"Total Quantity: {args.total_quantity}")
        print(f"Duration: {args.duration_minutes} minutes")
        print(f"Interval: {args.interval_seconds} seconds")
        print("="*60 + "\n")
        
        # Execute
        result = twap.execute()
        
        # Print results
        print("\n" + "="*60)
        print(f"✓ TWAP EXECUTION {result['status']}")
        print("="*60)
        print(f"Symbol: {result['symbol']}")
        print(f"Side: {result['side']}")
        print(f"Total Quantity: {result['total_quantity']}")
        print(f"Executed Quantity: {result['executed_quantity']}")
        print(f"Average Price (VWAP): {result['average_price']:.2f}")
        print(f"Chunks Planned: {result['num_chunks']}")
        print(f"Chunks Executed: {result['num_executed']}")
        print(f"Status: {result['status']}")
        
        if result['executed_quantity'] > 0:
            total_cost = result['executed_quantity'] * result['average_price']
            print(f"Total Cost: {total_cost:.2f} USDT")
        
        print("="*60 + "\n")
        
        return 0 if result['status'] == 'COMPLETED' else 1
        
    except KeyboardInterrupt:
        print("\n\n⚠️  TWAP execution interrupted by user")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")
        logger.error(f"TWAP execution failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
