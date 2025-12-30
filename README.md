# Binance Futures Trading Bot

## Overview

This document provides comprehensive documentation for a professional-grade command-line trading bot designed for the Binance USDT-M Futures Testnet platform. The system implements multiple order types, advanced trading strategies, and robust error handling mechanisms suitable for automated trading operations.

## System Capabilities

The trading bot provides the following core functionalities:

- Market order execution with immediate price execution
- Limit order placement with configurable time-in-force options
- Stop-limit orders for automated stop-loss and breakout strategies
- OCO (One-Cancels-the-Other) orders combining take-profit and stop-loss
- TWAP (Time-Weighted Average Price) strategy for large order execution
- Grid trading strategy for automated range-bound trading
- Multi-level logging system with file rotation and colored console output
- Comprehensive input validation against exchange trading rules
- Automatic retry mechanism with exponential backoff for network failures
- Balance verification with fee calculation before order placement

## System Requirements

### Software Prerequisites

- Python version 3.8 or higher
- Active Binance Futures Testnet account
- Valid API Key and Secret Key from Binance Testnet platform

### Hardware Requirements

- Minimum 2GB RAM
- Stable internet connection
- Sufficient disk space for log files (approximately 50MB)

## Installation Instructions

### Step 1: Navigate to Project Directory

```bash
cd Binance_Bot_Root
```

### Step 2: Create Python Virtual Environment

Creating a virtual environment ensures dependency isolation:

```bash
python -m venv venv
```

Activate the virtual environment:

**Windows:**
```bash
venv\Scripts\activate
```

**macOS and Linux:**
```bash
source venv/bin/activate
```

### Step 3: Install Required Dependencies

Install all required Python packages from the requirements file:

```bash
pip install -r requirements.txt
```

This will install the following primary dependencies:
- python-binance for Binance API integration
- colorama for cross-platform colored terminal output
- pandas for data manipulation
- numpy for numerical computations
- hypothesis for property-based testing
- pytest for test execution

### Step 4: Configure Environment Variables

Create a configuration file from the provided template:

```bash
cp .env.example .env
```

Edit the `.env` file with your actual credentials:

```env
BINANCE_API_KEY=your_actual_api_key_here
BINANCE_API_SECRET=your_actual_api_secret_here
BINANCE_TESTNET=True
LOG_LEVEL=INFO
MAX_RETRY_ATTEMPTS=3
```

**Configuration Parameters:**
- `BINANCE_API_KEY`: Your Binance Testnet API key
- `BINANCE_API_SECRET`: Your Binance Testnet secret key
- `BINANCE_TESTNET`: Set to True for testnet operation
- `LOG_LEVEL`: Logging verbosity (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- `MAX_RETRY_ATTEMPTS`: Number of retry attempts for failed API calls

## Initial Setup and Configuration

### Obtaining Binance Testnet Credentials

1. Navigate to the Binance Futures Testnet website at https://testnet.binancefuture.com
2. Complete the registration process for a testnet account
3. Access the API Management section in your account settings
4. Generate a new API Key and Secret Key pair
5. Copy the generated credentials to your `.env` file
6. The testnet account will be automatically funded with test USDT

### Verifying Installation

Test the installation by checking your account balance:

```bash
python -m src.main balance
```

Expected output should display your available USDT balance.

## Basic Operations

### Account Information Commands

**Check Account Balance:**
```bash
python -m src.main balance
```

This command displays the available USDT balance in your testnet account.

**View Open Positions:**
```bash
python -m src.main positions
```

This command lists all currently open orders with detailed information including order ID, symbol, side, type, price, quantity, and status.

**Access Help Documentation:**
```bash
python -m src.main --help
```

This command displays comprehensive help information for all available commands.

## Order Type Implementations

### Market Orders

Market orders execute immediately at the current best available market price.

**Syntax:**
```bash
python -m src.main market <SYMBOL> <SIDE> <QUANTITY>
```

**Examples:**
```bash
python -m src.main market BTCUSDT BUY 0.01
python -m src.main market ETHUSDT SELL 0.1
```

**Operational Characteristics:**
- Immediate execution at current market price
- Automatic balance verification before order placement
- Real-time price estimation and logging
- Suitable for urgent position entry or exit

### Limit Orders

Limit orders execute only when the market price reaches the specified limit price.

**Syntax:**
```bash
python -m src.main limit <SYMBOL> <SIDE> <QUANTITY> <PRICE> [TIME_IN_FORCE]
```

**Examples:**
```bash
# Basic limit order with default GTC time-in-force
python -m src.main limit BTCUSDT BUY 0.01 44000

# Limit order with IOC time-in-force
python -m src.main limit BTCUSDT SELL 0.01 46000 IOC
```

**Time-in-Force Options:**
- `GTC` (Good Till Cancel): Order remains active until filled or manually cancelled
- `IOC` (Immediate or Cancel): Order fills immediately or cancels unfilled portion
- `FOK` (Fill or Kill): Order must fill completely immediately or cancel entirely

**Operational Characteristics:**
- Price deviation warnings when limit price exceeds 5% from current market price
- Order status checking capabilities
- Support for order cancellation
- Suitable for price-specific entry or exit strategies

### Stop-Limit Orders

Stop-limit orders trigger a limit order when the market reaches a specified stop price.

**Syntax:**
```bash
python -m src.main stop-limit <SYMBOL> <SIDE> <QUANTITY> <STOP_PRICE> <LIMIT_PRICE>
```

**Examples:**
```bash
# Stop-loss order: Sell when price drops to 44000, execute at 43900
python -m src.main stop-limit BTCUSDT SELL 0.01 44000 43900

# Buy breakout order: Buy when price rises to 46000, execute at 46100
python -m src.main stop-limit BTCUSDT BUY 0.01 46000 46100
```

**Use Cases:**
- Stop-loss protection for existing positions
- Breakout trading strategies
- Automated risk management
- Conditional order execution

**Operational Characteristics:**
- Validates price relationships based on order side
- Monitors market price for stop trigger
- Executes limit order upon stop price activation

### OCO Orders (One-Cancels-the-Other)

OCO orders place both take-profit and stop-loss orders simultaneously, with one order cancelling the other upon execution.

**Syntax:**
```bash
python -m src.main oco <SYMBOL> <SIDE> <QUANTITY> <TAKE_PROFIT> <STOP_LOSS> <STOP_LIMIT>
```

**Examples:**
```bash
# Exit LONG position with profit target and stop loss
python -m src.main oco BTCUSDT SELL 0.01 46000 44000 43900

# Exit SHORT position with profit target and stop loss
python -m src.main oco BTCUSDT BUY 0.01 44000 46000 46100
```

**Parameters:**
- `TAKE_PROFIT`: Target price for profit realization
- `STOP_LOSS`: Trigger price for loss limitation
- `STOP_LIMIT`: Execution price for stop loss order

**Important Note:** Manual monitoring is required. When one order executes, the other order should be manually cancelled as Binance Futures does not provide atomic OCO functionality.

## Advanced Trading Strategies

### TWAP Strategy (Time-Weighted Average Price)

The TWAP strategy divides large orders into smaller chunks executed at regular intervals over a specified time period.

**Syntax:**
```bash
python -m src.main twap <SYMBOL> <SIDE> <QUANTITY> <DURATION> <INTERVAL>
```

**Example:**
```bash
# Buy 1.0 BTC over 30 minutes with orders every 60 seconds
python -m src.main twap BTCUSDT BUY 1.0 30 60
```

**Parameters:**
- `QUANTITY`: Total quantity to execute across all chunks
- `DURATION`: Total execution time in minutes
- `INTERVAL`: Time between chunk executions in seconds

**Operational Characteristics:**
- Reduces market impact of large orders
- Achieves better average execution prices
- Automatic execution pause when price movement exceeds 2% threshold
- Balance verification before each chunk execution
- Volume-weighted average price (VWAP) calculation for performance analysis

**Algorithm Details:**
1. Calculate number of chunks based on duration and interval
2. Divide total quantity by number of chunks
3. Round each chunk to exchange lot size requirements
4. Execute chunks at specified intervals
5. Monitor price movement and pause if threshold exceeded
6. Calculate final VWAP from all executions

### Grid Trading Strategy

Grid trading automates buy-low and sell-high operations within a defined price range.

**Syntax:**
```bash
python -m src.main grid <ACTION> <SYMBOL> [LOWER] [UPPER] [LEVELS] [QUANTITY]
```

**Examples:**
```bash
# Start grid with 10 levels between 44000-46000, 0.001 BTC per level
python -m src.main grid start BTCUSDT 44000 46000 10 0.001

# Check current grid status
python -m src.main grid status BTCUSDT

# Stop grid and cancel all orders
python -m src.main grid stop BTCUSDT
```

**Parameters:**
- `LOWER`: Minimum price boundary for grid
- `UPPER`: Maximum price boundary for grid
- `LEVELS`: Number of price levels in grid
- `QUANTITY`: Order quantity at each grid level

**Operational Characteristics:**
- Automatic calculation of equally-spaced grid levels
- Buy orders placed below current market price
- Sell orders placed above current market price
- Continuous monitoring for filled orders
- Automatic rebalancing when orders execute
- Profit tracking across completed trading cycles

**Algorithm Details:**
1. Calculate grid spacing: (upper - lower) / (levels - 1)
2. Generate price levels with equal spacing
3. Place initial orders at all levels
4. Monitor for order fills
5. When buy order fills, place corresponding sell order
6. When sell order fills, place corresponding buy order
7. Track profit from completed buy-sell cycles

## Utility Commands

### Balance Inquiry

```bash
python -m src.main balance
```

Displays the available USDT balance in the trading account.

### Position Monitoring

```bash
python -m src.main positions
```

Lists all open orders with comprehensive details:
- Order identification number
- Trading pair symbol
- Order side (BUY or SELL)
- Order type (MARKET, LIMIT, STOP, etc.)
- Order price
- Order quantity
- Current order status

### Order History Retrieval

```bash
# View last 10 orders
python -m src.main history --limit 10

# View history for specific symbol
python -m src.main history --symbol BTCUSDT
```

Retrieves historical order information for analysis and record-keeping.

## System Architecture

### Directory Structure

```
Binance_Bot_Root/
├── src/                       # Source code directory
│   ├── __init__.py           # Package initialization
│   ├── config.py             # Configuration management
│   ├── client.py             # Binance API client wrapper
│   ├── validators.py         # Input validation logic
│   ├── logger_config.py      # Logging configuration
│   ├── exceptions.py         # Custom exception definitions
│   ├── models.py             # Data model definitions
│   ├── main.py               # CLI interface entry point
│   ├── orders/               # Order type implementations
│   │   ├── base_order.py     # Abstract base class
│   │   ├── market_orders.py  # Market order implementation
│   │   └── limit_orders.py   # Limit order implementation
│   ├── advanced/             # Advanced strategy implementations
│   │   ├── stop_limit.py     # Stop-limit order implementation
│   │   ├── oco.py            # OCO order implementation
│   │   ├── twap.py           # TWAP strategy implementation
│   │   └── grid.py           # Grid trading implementation
│   └── utils/                # Utility functions
│       └── helpers.py        # Helper functions
├── tests/                    # Test suite directory
├── logs/                     # Log file directory
│   ├── bot.log              # Main application log
│   └── error.log            # Error-specific log
├── data/                     # Data storage directory
├── requirements.txt          # Python dependencies
├── .env.example             # Environment configuration template
├── .gitignore               # Git ignore rules
└── README.md                # This documentation file
```

## Logging System

### Log File Management

The system implements a comprehensive logging infrastructure with multiple output handlers:

**Main Log File (`logs/bot.log`):**
- Contains all log levels from DEBUG to CRITICAL
- Implements rotating file handler with 10MB maximum size
- Maintains 5 backup files for historical reference
- Includes all operational information and debugging details

**Error Log File (`logs/error.log`):**
- Contains only ERROR and CRITICAL level messages
- Facilitates quick identification of system issues
- Separate from main log for focused error analysis

### Log Level Descriptions

- **DEBUG**: Detailed information for diagnosing problems, including API requests and responses, calculation details, and internal state changes
- **INFO**: Confirmation that operations are working as expected, including order placements, executions, and validation successes
- **WARNING**: Indication of potential issues that do not prevent operation, such as price deviations, low balance warnings, and rate limit approaches
- **ERROR**: Serious problems that prevented specific operations, including failed orders, API errors, and validation failures
- **CRITICAL**: System-level failures requiring immediate attention, such as authentication errors and configuration problems

### Console Output

The system provides color-coded console output for improved readability:
- Green text indicates successful operations
- Red text indicates errors and failures
- Yellow text indicates warnings and cautions
- Blue text indicates informational messages

## Error Handling Mechanisms

### Automatic Retry Logic

Network-related errors trigger an automatic retry mechanism with exponential backoff:

- **Attempt 1**: Immediate execution
- **Attempt 2**: 1 second delay before retry
- **Attempt 3**: 2 seconds delay before retry
- **Attempt 4**: 4 seconds delay before retry

Non-retryable errors such as authentication failures and validation errors fail immediately without retry attempts.

### Input Validation

All user inputs undergo comprehensive validation before API submission:

- **Symbol Validation**: Verifies trading pair exists on Binance Futures
- **Quantity Validation**: Ensures quantity meets minimum, maximum, and step size requirements
- **Price Validation**: Ensures price meets minimum, maximum, and tick size requirements
- **Balance Validation**: Verifies sufficient funds including 0.04% taker fee
- **Price Relationship Validation**: Validates logical price relationships for stop-limit and OCO orders

### Balance Protection

The system implements multiple layers of balance protection:

- Automatic balance checking before every order placement
- Fee buffer calculation including 0.04% taker fee
- Clear error messages displaying required versus available balance
- Prevention of orders that would exceed available funds

## Development and Testing

### Running the Test Suite

Execute all tests with verbose output:
```bash
pytest tests/ -v
```

Run tests with coverage reporting:
```bash
pytest tests/ -v --cov=src --cov-report=html
```

Run specific test file:
```bash
pytest tests/test_validators.py -v
```

### Code Quality Standards

The codebase adheres to the following standards:

- PEP 8 style guidelines for Python code
- Comprehensive type hints for all function signatures
- Detailed docstrings for all modules, classes, and functions
- Modular architecture with clear separation of concerns
- Consistent naming conventions throughout

### Extending Functionality

To add new features to the system:

1. Create a new module in the appropriate directory (`orders/` for order types, `advanced/` for strategies)
2. Inherit from `BaseOrder` class for order type implementations
3. Implement required `validate()` and `execute()` methods
4. Add corresponding CLI command in `src/main.py`
5. Create comprehensive tests in `tests/` directory
6. Update documentation to reflect new functionality

## Troubleshooting Guide

### Common Issues and Solutions

**Issue: Authentication Failure**
```
ERROR: Authentication failed: Invalid API credentials
```
**Solution:** Verify that your `.env` file contains correct API key and secret from Binance Testnet. Ensure no extra spaces or characters are present.

**Issue: Symbol Not Found**
```
ERROR: Symbol 'BTCUSD' not found on Binance Futures
```
**Solution:** Use the correct symbol format. Binance Futures uses USDT-margined symbols such as `BTCUSDT`, not `BTCUSD`.

**Issue: Insufficient Balance**
```
ERROR: Insufficient balance. Required: 450.18 USDT, Available: 100.00 USDT
```
**Solution:** Either reduce the order quantity to match available funds or add more test USDT to your testnet account.

**Issue: Quantity Validation Error**
```
ERROR: Quantity 0.001 below minimum 0.01 for BTCUSDT
```
**Solution:** Increase the order quantity to meet the minimum requirement specified by the exchange for the trading pair.

**Issue: Connection Timeout**
```
ERROR: Connection timeout after 3 retry attempts
```
**Solution:** Verify internet connectivity and check if Binance Testnet is accessible. Consider increasing `MAX_RETRY_ATTEMPTS` in `.env` file.

### Diagnostic Steps

1. Review detailed error information in `logs/bot.log`
2. Verify you are using Binance Testnet credentials, not mainnet
3. Confirm API keys have appropriate permissions enabled
4. Test network connectivity to Binance Testnet endpoints
5. Verify Python version meets minimum requirements (3.8+)

## Security Considerations

### Best Practices

1. **Environment File Protection**: Never commit the `.env` file to version control. The file is included in `.gitignore` for protection.

2. **Testnet Usage**: Always use Binance Testnet for development and testing. Never use mainnet credentials in development environments.

3. **API Permission Limitation**: Configure API keys with minimum required permissions. Use read-only keys when full trading permissions are not necessary.

4. **Key Rotation**: Generate new API keys periodically to maintain security. Revoke old keys after rotation.

5. **Log Monitoring**: Regularly review log files for suspicious activity or unauthorized access attempts.

6. **Secure Storage**: Store API credentials securely and never share them via insecure channels.

## Performance Optimization

### Recommended Practices

1. **TWAP for Large Orders**: Use TWAP strategy for orders that might significantly impact market price. This reduces slippage and achieves better average prices.

2. **Grid Range Selection**: Set grid trading ranges based on historical volatility analysis. Wider ranges suit more volatile markets, while narrower ranges suit stable markets.

3. **Balance Monitoring**: Maintain sufficient balance for active strategies. Grid trading and TWAP require adequate funds for multiple orders.

4. **Limit Order Preference**: Use limit orders instead of market orders when immediate execution is not critical. This provides better price control and reduces trading costs.

5. **Regular Log Review**: Monitor log files regularly to identify and address issues before they impact trading operations.

## Disclaimer and Legal Notice

This trading bot is designed exclusively for use with the Binance Futures Testnet platform. The software is provided for educational and testing purposes only.

**Important Warnings:**

- Cryptocurrency trading involves substantial risk of financial loss
- This software is provided "as is" without warranty of any kind, express or implied
- The authors and contributors are not responsible for any financial losses incurred through use of this software
- Users are solely responsible for their trading decisions and outcomes
- This software should not be used with real funds without thorough testing and understanding
- Past performance does not guarantee future results

**Testnet Limitation:**

This bot is configured for Binance Futures Testnet only. Do not use mainnet credentials with this software without proper modification and extensive testing.

## Support and Contribution

For questions, issues, or suggestions regarding this project, please contact the project maintainer through the appropriate channels. Contributions to improve the codebase are welcome following standard open-source contribution guidelines.

---

**Documentation Version:** 1.0  
**Last Updated:** December 30, 2024  
**Target Platform:** Binance USDT-M Futures Testnet  
**Python Version:** 3.8+
