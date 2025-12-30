"""
Unified CLI interface for the Binance Futures Trading Bot.

This module provides a main entry point with subcommands for all bot functions.
"""

import sys
import argparse
from colorama import Fore, Style, init as colorama_init
from .config import Config
from .client import BinanceClientWrapper
from .validators import Validator
from .orders.market_orders import MarketOrder
from .orders.limit_orders import LimitOrder
from .advanced.stop_limit import StopLimitOrder
from .advanced.oco import OCOOrder
from .advanced.twap import TWAPStrategy
from .advanced.grid import GridStrategy
from .logger_config import get_logger
from .exceptions import BotException


# Initialize colorama
colorama_init(autoreset=True)

logger = get_logger(__name__)


class CLI:
    """
    Command-line interface for trading bot.
    
    Provides unified access to all bot functions through subcommands.
    """
    
    def __init__(self):
        """Initialize CLI with argument parser."""
        self.parser = self._create_parser()
        self.client = None
        self.validator = None
    
    def _create_parser(self) -> argparse.ArgumentParser:
        """
        Create argument parser with subcommands.
        
        Returns:
            Configured argument parser
        """
        parser = argparse.ArgumentParser(
            description='Binance Futures Trading Bot - Professional CLI Trading Tool',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  # Market order
  python -m src.main market BTCUSDT BUY 0.01
  
  # Limit order
  python -m src.main limit BTCUSDT SELL 0.01 46000
  
  # Stop-limit order
  python -m src.main stop-limit BTCUSDT SELL 0.01 44000 43900
  
  # OCO order
  python -m src.main oco BTCUSDT SELL 0.01 46000 44000 43900
  
  # TWAP strategy
  python -m src.main twap BTCUSDT BUY 1.0 30 60
  
  # Grid trading
  python -m src.main grid start BTCUSDT 44000 46000 10 0.001
  
  # Check balance
  python -m src.main balance
  
  # View positions
  python -m src.main positions
  
  # Order history
  python -m src.main history --limit 10
            """
        )
        
        subparsers = parser.add_subparsers(dest='command', help='Command to execute')
        
        # Market order
        market_parser = subparsers.add_parser('market', help='Execute market order')
        market_parser.add_argument('symbol', help='Trading pair (e.g., BTCUSDT)')
        market_parser.add_argument('side', help='Order side (BUY/SELL)')
        market_parser.add_argument('quantity', type=float, help='Order quantity')
        
        # Limit order
        limit_parser = subparsers.add_parser('limit', help='Execute limit order')
        limit_parser.add_argument('symbol', help='Trading pair')
        limit_parser.add_argument('side', help='Order side (BUY/SELL)')
        limit_parser.add_argument('quantity', type=float, help='Order quantity')
        limit_parser.add_argument('price', type=float, help='Limit price')
        limit_parser.add_argument('--tif', default='GTC', help='Time in force (GTC/IOC/FOK)')
        
        # Stop-limit order
        stop_parser = subparsers.add_parser('stop-limit', help='Execute stop-limit order')
        stop_parser.add_argument('symbol', help='Trading pair')
        stop_parser.add_argument('side', help='Order side (BUY/SELL)')
        stop_parser.add_argument('quantity', type=float, help='Order quantity')
        stop_parser.add_argument('stop_price', type=float, help='Stop price')
        stop_parser.add_argument('limit_price', type=float, help='Limit price')
        
        # OCO order
        oco_parser = subparsers.add_parser('oco', help='Execute OCO order')
        oco_parser.add_argument('symbol', help='Trading pair')
        oco_parser.add_argument('side', help='Order side (BUY/SELL)')
        oco_parser.add_argument('quantity', type=float, help='Order quantity')
        oco_parser.add_argument('take_profit', type=float, help='Take profit price')
        oco_parser.add_argument('stop_loss', type=float, help='Stop loss price')
        oco_parser.add_argument('stop_limit', type=float, help='Stop limit price')
        
        # TWAP strategy
        twap_parser = subparsers.add_parser('twap', help='Execute TWAP strategy')
        twap_parser.add_argument('symbol', help='Trading pair')
        twap_parser.add_argument('side', help='Order side (BUY/SELL)')
        twap_parser.add_argument('quantity', type=float, help='Total quantity')
        twap_parser.add_argument('duration', type=int, help='Duration in minutes')
        twap_parser.add_argument('interval', type=int, help='Interval in seconds')
        
        # Grid trading
        grid_parser = subparsers.add_parser('grid', help='Grid trading strategy')
        grid_parser.add_argument('action', choices=['start', 'status', 'stop'], help='Grid action')
        grid_parser.add_argument('symbol', help='Trading pair')
        grid_parser.add_argument('lower', type=float, nargs='?', help='Lower bound')
        grid_parser.add_argument('upper', type=float, nargs='?', help='Upper bound')
        grid_parser.add_argument('levels', type=int, nargs='?', help='Grid levels')
        grid_parser.add_argument('quantity', type=float, nargs='?', help='Quantity per grid')
        
        # Balance
        subparsers.add_parser('balance', help='Check account balance')
        
        # Positions
        subparsers.add_parser('positions', help='View open positions')
        
        # History
        history_parser = subparsers.add_parser('history', help='View order history')
        history_parser.add_argument('--limit', type=int, default=10, help='Number of orders')
        history_parser.add_argument('--symbol', help='Filter by symbol')
        
        return parser
    
    def _initialize_client(self) -> None:
        """Initialize client and validator."""
        if self.client is None:
            Config.load_env()
            Config.validate_config()
            self.client = BinanceClientWrapper()
            self.validator = Validator(self.client)
    
    def execute_market_order(self, args) -> int:
        """Execute market order."""
        try:
            self._initialize_client()
            
            order = MarketOrder(
                self.client, self.validator,
                args.symbol, args.side, args.quantity
            )
            order.validate()
            result = order.execute()
            
            self._print_success("MARKET ORDER EXECUTED")
            self._print_order_result(result)
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def execute_limit_order(self, args) -> int:
        """Execute limit order."""
        try:
            self._initialize_client()
            
            order = LimitOrder(
                self.client, self.validator,
                args.symbol, args.side, args.quantity,
                args.price, args.tif
            )
            order.validate()
            result = order.execute()
            
            self._print_success("LIMIT ORDER PLACED")
            self._print_order_result(result)
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def execute_stop_limit_order(self, args) -> int:
        """Execute stop-limit order."""
        try:
            self._initialize_client()
            
            order = StopLimitOrder(
                self.client, self.validator,
                args.symbol, args.side, args.quantity,
                args.stop_price, args.limit_price
            )
            order.validate()
            result = order.execute()
            
            self._print_success("STOP-LIMIT ORDER PLACED")
            self._print_order_result(result)
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def execute_oco_order(self, args) -> int:
        """Execute OCO order."""
        try:
            self._initialize_client()
            
            order = OCOOrder(
                self.client, self.validator,
                args.symbol, args.side, args.quantity,
                args.take_profit, args.stop_loss, args.stop_limit
            )
            order.validate()
            result = order.execute()
            
            self._print_success("OCO ORDER PLACED")
            print(f"{Fore.CYAN}Take-Profit Order: {result['take_profit_order_id']}")
            print(f"{Fore.CYAN}Stop-Loss Order: {result['stop_loss_order_id']}")
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def execute_twap(self, args) -> int:
        """Execute TWAP strategy."""
        try:
            self._initialize_client()
            
            twap = TWAPStrategy(
                self.client, self.validator,
                args.symbol, args.side, args.quantity,
                args.duration, args.interval
            )
            twap.validate()
            
            self._print_info("Starting TWAP execution...")
            result = twap.execute()
            
            self._print_success(f"TWAP {result['status']}")
            print(f"{Fore.CYAN}Average Price: {result['average_price']:.2f}")
            print(f"{Fore.CYAN}Executed: {result['executed_quantity']}/{result['total_quantity']}")
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def execute_grid(self, args) -> int:
        """Execute grid strategy."""
        try:
            self._initialize_client()
            
            if args.action == 'start':
                if not all([args.lower, args.upper, args.levels, args.quantity]):
                    self._print_error("Grid start requires: lower upper levels quantity")
                    return 1
                
                grid = GridStrategy(
                    self.client, self.validator,
                    args.symbol, args.lower, args.upper,
                    args.levels, args.quantity
                )
                grid.validate()
                result = grid.start()
                
                self._print_success("GRID STRATEGY STARTED")
                print(f"{Fore.CYAN}Orders Placed: {result['orders_placed']}")
                print(f"{Fore.CYAN}Grid Levels: {result['grid_levels']}")
                
            else:
                self._print_warning(f"Grid {args.action} not fully implemented")
            
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def show_balance(self) -> int:
        """Display account balance."""
        try:
            self._initialize_client()
            
            balance = self.client.get_account_balance()
            
            print("\n" + "="*60)
            print(f"{Fore.GREEN}💰 ACCOUNT BALANCE")
            print("="*60)
            print(f"{Fore.CYAN}Available USDT: {Fore.WHITE}{balance:.2f}")
            print("="*60 + "\n")
            
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def show_positions(self) -> int:
        """Display open positions."""
        try:
            self._initialize_client()
            
            # Get open orders as proxy for positions
            orders = self.client.get_open_orders()
            
            print("\n" + "="*60)
            print(f"{Fore.GREEN}📊 OPEN ORDERS")
            print("="*60)
            
            if not orders:
                print(f"{Fore.YELLOW}No open orders")
            else:
                for order in orders:
                    print(f"\n{Fore.CYAN}Order ID: {Fore.WHITE}{order['orderId']}")
                    print(f"{Fore.CYAN}Symbol: {Fore.WHITE}{order['symbol']}")
                    print(f"{Fore.CYAN}Side: {Fore.WHITE}{order['side']}")
                    print(f"{Fore.CYAN}Type: {Fore.WHITE}{order['type']}")
                    print(f"{Fore.CYAN}Price: {Fore.WHITE}{order.get('price', 'N/A')}")
                    print(f"{Fore.CYAN}Quantity: {Fore.WHITE}{order['origQty']}")
                    print(f"{Fore.CYAN}Status: {Fore.WHITE}{order['status']}")
            
            print("="*60 + "\n")
            
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def show_history(self, args) -> int:
        """Display order history."""
        try:
            self._initialize_client()
            
            self._print_info(f"Order history feature requires additional API calls")
            self._print_info(f"Use Binance web interface for detailed history")
            
            return 0
            
        except Exception as e:
            self._print_error(str(e))
            return 1
    
    def _print_success(self, message: str) -> None:
        """Print success message."""
        print(f"\n{Fore.GREEN}✓ {message}{Style.RESET_ALL}\n")
    
    def _print_error(self, message: str) -> None:
        """Print error message."""
        print(f"\n{Fore.RED}❌ ERROR: {message}{Style.RESET_ALL}\n")
    
    def _print_warning(self, message: str) -> None:
        """Print warning message."""
        print(f"\n{Fore.YELLOW}⚠️  {message}{Style.RESET_ALL}\n")
    
    def _print_info(self, message: str) -> None:
        """Print info message."""
        print(f"{Fore.BLUE}ℹ️  {message}{Style.RESET_ALL}")
    
    def _print_order_result(self, result: dict) -> None:
        """Print order result details."""
        print(f"{Fore.CYAN}Order ID: {Fore.WHITE}{result.get('orderId', 'N/A')}")
        print(f"{Fore.CYAN}Symbol: {Fore.WHITE}{result.get('symbol', 'N/A')}")
        print(f"{Fore.CYAN}Side: {Fore.WHITE}{result.get('side', 'N/A')}")
        print(f"{Fore.CYAN}Type: {Fore.WHITE}{result.get('type', 'N/A')}")
        print(f"{Fore.CYAN}Quantity: {Fore.WHITE}{result.get('quantity', 'N/A')}")
        if result.get('price'):
            print(f"{Fore.CYAN}Price: {Fore.WHITE}{result['price']}")
        print(f"{Fore.CYAN}Status: {Fore.WHITE}{result.get('status', 'N/A')}")
        print()
    
    def run(self) -> int:
        """
        Main entry point for CLI.
        
        Returns:
            Exit code (0 for success, 1 for error)
        """
        args = self.parser.parse_args()
        
        if not args.command:
            self.parser.print_help()
            return 0
        
        try:
            # Route to appropriate handler
            if args.command == 'market':
                return self.execute_market_order(args)
            elif args.command == 'limit':
                return self.execute_limit_order(args)
            elif args.command == 'stop-limit':
                return self.execute_stop_limit_order(args)
            elif args.command == 'oco':
                return self.execute_oco_order(args)
            elif args.command == 'twap':
                return self.execute_twap(args)
            elif args.command == 'grid':
                return self.execute_grid(args)
            elif args.command == 'balance':
                return self.show_balance()
            elif args.command == 'positions':
                return self.show_positions()
            elif args.command == 'history':
                return self.show_history(args)
            else:
                self._print_error(f"Unknown command: {args.command}")
                return 1
                
        except KeyboardInterrupt:
            print(f"\n\n{Fore.YELLOW}Operation cancelled by user{Style.RESET_ALL}")
            return 1
        except BotException as e:
            self._print_error(str(e))
            logger.error(f"Bot error: {str(e)}", exc_info=True)
            return 1
        except Exception as e:
            self._print_error(f"Unexpected error: {str(e)}")
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            return 1


def main():
    """Main entry point."""
    cli = CLI()
    sys.exit(cli.run())


if __name__ == '__main__':
    main()
