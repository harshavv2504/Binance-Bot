# Binance Futures Trading Bot - User Manual

## 📖 Simple Guide for Beginners

This manual will teach you how to use the trading bot to place orders on Binance Futures. No technical knowledge required!

---

## 🎯 What You Need to Know First

### Important Rule: Minimum Order Size
**Every order must be worth at least 100 USDT (about $100)**

Examples:
- ✅ 0.002 BTC at $87,000 = $174 (OK)
- ❌ 0.001 BTC at $87,000 = $87 (TOO SMALL)

**Quick tip**: At current BTC prices, always use at least 0.002 BTC per order.

---

## 📊 Basic Commands

### 1. Check Your Balance

**What it does**: Shows how much money you have available

**Command**:
```bash
python -m src.main balance
```

**Example Output**:
```
💰 ACCOUNT BALANCE
Available USDT: 5000.00
```

**When to use**: Before placing any orders to make sure you have enough money

---

### 2. View Your Open Orders

**What it does**: Shows all orders that are waiting to be filled

**Command**:
```bash
python -m src.main positions
```

**Example Output**:
```
📊 OPEN ORDERS

Order ID: 11264291111
Symbol: BTCUSDT
Side: SELL
Type: LIMIT
Price: 95000
Quantity: 0.002
Status: NEW
```

**When to use**: To check what orders you have active

---

## 🛒 Placing Orders

### 1. Market Order (Buy/Sell Immediately)

**What it does**: Buys or sells RIGHT NOW at the current market price

**When to use**: When you want to enter or exit a position immediately

**Command Format**:
```bash
python -m src.main market [SYMBOL] [BUY/SELL] [QUANTITY]
```

**Real Examples**:

**Buy 0.002 BTC immediately**:
```bash
python -m src.main market BTCUSDT BUY 0.002
```

**Sell 0.002 BTC immediately**:
```bash
python -m src.main market BTCUSDT SELL 0.002
```

**What happens**:
- Order executes instantly at current market price
- You'll see confirmation with order ID
- Your balance updates immediately

**⚠️ Warning**: Price may vary slightly from what you see due to market movement

---

### 2. Limit Order (Buy/Sell at Specific Price)

**What it does**: Places an order that only executes when price reaches your target

**When to use**: When you want to buy at a lower price or sell at a higher price

**Command Format**:
```bash
python -m src.main limit [SYMBOL] [BUY/SELL] [QUANTITY] [PRICE] [GTC]
```

**Real Examples**:

**Sell 0.002 BTC when price reaches $95,000**:
```bash
python -m src.main limit BTCUSDT SELL 0.002 95000 GTC
```

**Buy 0.002 BTC when price drops to $85,000**:
```bash
python -m src.main limit BTCUSDT BUY 0.002 85000 GTC
```

**What happens**:
- Order sits and waits for your price
- Executes automatically when price is reached
- Stays active until filled or cancelled (GTC = Good Till Cancel)

**💡 Tip**: Use this to take profits or buy dips while you sleep!

---

### 3. Stop-Limit Order (Stop Loss Protection)

**What it does**: Automatically sells if price drops to protect you from losses

**When to use**: To limit your losses on a position

**Command Format**:
```bash
python -m src.main stop-limit [SYMBOL] [BUY/SELL] [QUANTITY] [STOP_PRICE] [LIMIT_PRICE]
```

**Real Example**:

**Sell 0.002 BTC if price drops to $86,000 (execute at $85,500)**:
```bash
python -m src.main stop-limit BTCUSDT SELL 0.002 86000 85500
```

**How it works**:
1. You own BTC at $87,000
2. Price drops to $86,000 → Order triggers
3. Sells at $85,500 or better
4. You're protected from bigger losses!

**Understanding the two prices**:
- **Stop Price** ($86,000): When to activate the order
- **Limit Price** ($85,500): Minimum price you'll accept

**💡 Tip**: Set stop price slightly above your limit price for better execution

---

### 4. OCO Order (Take Profit + Stop Loss Together)

**What it does**: Places BOTH a profit target and stop loss at the same time

**When to use**: When you want to protect profits AND limit losses automatically

**Command Format**:
```bash
python -m src.main oco [SYMBOL] [BUY/SELL] [QUANTITY] [TAKE_PROFIT] [STOP_LOSS] [STOP_LIMIT]
```

**Real Example**:

**Sell 0.002 BTC with profit target at $90,000 OR stop loss at $86,000**:
```bash
python -m src.main oco BTCUSDT SELL 0.002 90000 86000 85500
```

**How it works**:
1. You own BTC at $87,000
2. If price goes UP to $90,000 → Takes profit ✅
3. If price goes DOWN to $86,000 → Stops loss ✅
4. Whichever happens first, the other order should be cancelled

**Understanding the three prices**:
- **Take Profit** ($90,000): Your profit target
- **Stop Loss** ($86,000): Your loss limit trigger
- **Stop Limit** ($85,500): Minimum price for stop loss

**⚠️ Important**: You need to manually cancel the other order when one fills

---

## 🎓 Advanced Strategies

### 5. TWAP Strategy (Split Large Orders)

**What it does**: Splits a big order into smaller pieces over time

**When to use**: When you want to buy/sell a lot without moving the market

**Command Format**:
```bash
python -m src.main twap [SYMBOL] [BUY/SELL] [TOTAL_QUANTITY] [MINUTES] [SECONDS]
```

**Real Example**:

**Buy 0.012 BTC over 2 minutes, placing orders every 30 seconds**:
```bash
python -m src.main twap BTCUSDT BUY 0.012 2 30
```

**How it works**:
1. Total: 0.012 BTC
2. Time: 2 minutes
3. Interval: 30 seconds
4. Result: 4 orders of 0.003 BTC each

**Timeline**:
- 0:00 → Buy 0.003 BTC
- 0:30 → Buy 0.003 BTC
- 1:00 → Buy 0.003 BTC
- 1:30 → Buy 0.003 BTC

**Why use this**:
- Reduces market impact
- Gets better average price
- Avoids buying all at a peak

**💡 Tip**: Make sure each chunk is ≥100 USDT (use at least 0.012 BTC total)

---

### 6. Grid Trading (Automated Buy Low, Sell High)

**What it does**: Places multiple buy and sell orders at different price levels

**When to use**: In sideways markets to profit from price swings

**Command Format**:
```bash
python -m src.main grid start [SYMBOL] [LOW_PRICE] [HIGH_PRICE] [LEVELS] [QUANTITY]
```

**Real Example**:

**Create 5 grid levels between $85,000 and $90,000, each 0.002 BTC**:
```bash
python -m src.main grid start BTCUSDT 85000 90000 5 0.002
```

**How it works**:

Current price: $87,000

**Grid levels created**:
1. $85,000 → BUY 0.002 BTC
2. $86,250 → BUY 0.002 BTC
3. $87,500 → BUY 0.002 BTC
4. $88,750 → SELL 0.002 BTC
5. $90,000 → SELL 0.002 BTC

**What happens**:
- Price drops to $86,250 → Buys automatically
- Price rises to $88,750 → Sells automatically
- Profit from each swing!

**Why use this**:
- Automated trading 24/7
- Profits from volatility
- No emotions involved

**💡 Tip**: Works best in ranging markets (not strong trends)

---

## 📝 Step-by-Step Examples

### Example 1: Simple Buy and Sell

**Goal**: Buy BTC now, sell when it goes up

**Step 1 - Check balance**:
```bash
python -m src.main balance
```
Result: You have 5000 USDT ✅

**Step 2 - Buy BTC immediately**:
```bash
python -m src.main market BTCUSDT BUY 0.002
```
Result: Bought 0.002 BTC at ~$87,000 ✅

**Step 3 - Set sell order at higher price**:
```bash
python -m src.main limit BTCUSDT SELL 0.002 95000 GTC
```
Result: Order placed, will sell when price hits $95,000 ✅

**Step 4 - Check your orders**:
```bash
python -m src.main positions
```
Result: See your sell order waiting ✅

---

### Example 2: Protected Trading with Stop Loss

**Goal**: Buy BTC with automatic profit target and loss protection

**Step 1 - Buy BTC**:
```bash
python -m src.main market BTCUSDT BUY 0.002
```
Bought at: $87,000

**Step 2 - Set profit target + stop loss**:
```bash
python -m src.main oco BTCUSDT SELL 0.002 90000 86000 85500
```

**What you've done**:
- If price goes to $90,000 → Profit of $3,000 per BTC ✅
- If price drops to $86,000 → Loss limited to $1,500 per BTC ✅
- You're protected both ways!

---

### Example 3: Accumulate BTC Slowly

**Goal**: Buy BTC gradually over time to get better average price

**Step 1 - Use TWAP to buy over 2 minutes**:
```bash
python -m src.main twap BTCUSDT BUY 0.012 2 30
```

**What happens**:
- Buys 0.003 BTC every 30 seconds
- Total: 0.012 BTC over 2 minutes
- Better average price than one big order

---

### Example 4: Automated Grid Trading

**Goal**: Profit from BTC price swings automatically

**Step 1 - Set up grid**:
```bash
python -m src.main grid start BTCUSDT 85000 90000 5 0.002
```

**What happens**:
- 5 orders placed automatically
- Buys when price drops
- Sells when price rises
- Runs 24/7 without you watching

**Step 2 - Check status anytime**:
```bash
python -m src.main positions
```

---

## 🎨 Understanding Order Types

### Quick Reference Table

| Order Type | Speed | Price Control | Use Case |
|------------|-------|---------------|----------|
| **Market** | Instant | No control | Need to buy/sell NOW |
| **Limit** | Waits | Full control | Want specific price |
| **Stop-Limit** | Waits | Controlled | Protect from losses |
| **OCO** | Waits | Dual control | Profit OR protect |
| **TWAP** | Gradual | Market-based | Large orders |
| **Grid** | Automated | Range-based | Sideways markets |

---

## 💡 Pro Tips

### 1. Always Check Balance First
```bash
python -m src.main balance
```
Make sure you have enough USDT before placing orders!

### 2. Start Small
- Test with minimum amounts (0.002 BTC)
- Learn how each order type works
- Increase size when comfortable

### 3. Use Stop Losses
Always protect your positions:
```bash
python -m src.main stop-limit BTCUSDT SELL 0.002 86000 85500
```

### 4. Monitor Your Orders
Check regularly:
```bash
python -m src.main positions
```

### 5. Remember the Minimum
Every order must be ≥100 USDT:
- At $87,000/BTC → Use at least 0.002 BTC
- At $50,000/BTC → Use at least 0.002 BTC
- At $100,000/BTC → Use at least 0.001 BTC

---

## ⚠️ Common Mistakes to Avoid

### ❌ Mistake 1: Order Too Small
```bash
python -m src.main market BTCUSDT BUY 0.001
```
**Error**: Order value = $87 (less than $100 minimum)

**Fix**: Use at least 0.002 BTC
```bash
python -m src.main market BTCUSDT BUY 0.002
```

---

### ❌ Mistake 2: Wrong Price Order
```bash
# Trying to SELL below current price with limit order
python -m src.main limit BTCUSDT SELL 0.002 80000 GTC
```
**Problem**: Current price is $87,000, your sell price is $80,000 (will execute immediately as market order)

**Fix**: Set sell price ABOVE current price
```bash
python -m src.main limit BTCUSDT SELL 0.002 95000 GTC
```

---

### ❌ Mistake 3: Forgetting to Check Orders
**Problem**: You have orders open but forgot about them

**Fix**: Check regularly
```bash
python -m src.main positions
```

---

### ❌ Mistake 4: No Stop Loss
**Problem**: Price drops and you lose more than planned

**Fix**: Always use stop loss
```bash
python -m src.main stop-limit BTCUSDT SELL 0.002 86000 85500
```

---

## 🆘 Quick Help

### Get Help for Any Command
```bash
python -m src.main --help
python -m src.main market --help
python -m src.main limit --help
python -m src.main stop-limit --help
python -m src.main oco --help
python -m src.main twap --help
python -m src.main grid --help
```

---

## 📞 Command Cheat Sheet

### Essential Commands
```bash
# Check balance
python -m src.main balance

# View orders
python -m src.main positions

# Buy now
python -m src.main market BTCUSDT BUY 0.002

# Sell now
python -m src.main market BTCUSDT SELL 0.002

# Sell at target price
python -m src.main limit BTCUSDT SELL 0.002 95000 GTC

# Stop loss
python -m src.main stop-limit BTCUSDT SELL 0.002 86000 85500

# Profit + Protection
python -m src.main oco BTCUSDT SELL 0.002 90000 86000 85500

# Gradual buy
python -m src.main twap BTCUSDT BUY 0.012 2 30

# Auto trading
python -m src.main grid start BTCUSDT 85000 90000 5 0.002
```

---

## 🎓 Learning Path

### Week 1: Basics
1. Check balance daily
2. Practice market orders (small amounts)
3. Try limit orders
4. Monitor your positions

### Week 2: Protection
1. Learn stop-limit orders
2. Practice OCO orders
3. Always use stop losses

### Week 3: Advanced
1. Try TWAP for larger orders
2. Experiment with grid trading
3. Combine strategies

---

## ✅ Safety Checklist

Before every trade:
- [ ] Checked my balance
- [ ] Order is ≥100 USDT
- [ ] Price makes sense
- [ ] Set stop loss (if holding)
- [ ] Know my profit target
- [ ] Understand the order type

---

## 🎯 Real Trading Scenarios

### Scenario 1: "I think BTC will go up"
```bash
# Buy now
python -m src.main market BTCUSDT BUY 0.002

# Set profit target
python -m src.main limit BTCUSDT SELL 0.002 95000 GTC

# Set stop loss
python -m src.main stop-limit BTCUSDT SELL 0.002 86000 85500
```

---

### Scenario 2: "I want to buy the dip"
```bash
# Set buy order below current price
python -m src.main limit BTCUSDT BUY 0.002 85000 GTC

# Wait for price to drop
# Order executes automatically when price hits $85,000
```

---

### Scenario 3: "I want to sell high"
```bash
# Already own BTC, set sell order above current price
python -m src.main limit BTCUSDT SELL 0.002 95000 GTC

# Wait for price to rise
# Order executes automatically when price hits $95,000
```

---

### Scenario 4: "I want protection while I sleep"
```bash
# Buy BTC
python -m src.main market BTCUSDT BUY 0.002

# Set OCO (profit OR stop loss)
python -m src.main oco BTCUSDT SELL 0.002 90000 86000 85500

# Sleep peacefully - you're protected both ways!
```

---

### Scenario 5: "I want to profit from volatility"
```bash
# Set up grid trading
python -m src.main grid start BTCUSDT 85000 90000 5 0.002

# Bot trades automatically 24/7
# Buys low, sells high repeatedly
```

---

## 📚 Glossary

**BTC**: Bitcoin  
**USDT**: Tether (stablecoin, ~$1)  
**BTCUSDT**: Bitcoin price in USDT  
**BUY**: Purchase cryptocurrency  
**SELL**: Sell cryptocurrency  
**Quantity**: How much to buy/sell (in BTC)  
**Price**: Target price in USDT  
**Market Order**: Buy/sell immediately  
**Limit Order**: Buy/sell at specific price  
**Stop Loss**: Automatic sell to limit losses  
**Take Profit**: Automatic sell to lock in gains  
**GTC**: Good Till Cancel (order stays until filled)  
**Grid**: Multiple orders at different prices  
**TWAP**: Time-Weighted Average Price  

---

## 🎉 You're Ready!

Start with small amounts, practice the basic commands, and gradually try advanced strategies. Remember:

1. **Always check balance first**
2. **Start small (0.002 BTC minimum)**
3. **Use stop losses**
4. **Monitor your orders**
5. **Learn from each trade**

Happy trading! 🚀

---

**Need Help?** Run any command with `--help` to see detailed instructions.

**Example**:
```bash
python -m src.main market --help
```
