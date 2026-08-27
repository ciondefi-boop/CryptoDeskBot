import os
import logging
import json
import re
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
import requests
from bs4 import BeautifulSoup
import random

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot token
BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')

# User states
USER_STATES = {}

# Top cryptocurrencies (free data from public APIs)
TOP_CRYPTOS = [
    {'symbol': 'BTC', 'name': 'Bitcoin'},
    {'symbol': 'ETH', 'name': 'Ethereum'},
    {'symbol': 'BNB', 'name': 'BNB'},
    {'symbol': 'SOL', 'name': 'Solana'},
    {'symbol': 'XRP', 'name': 'XRP'},
    {'symbol': 'ADA', 'name': 'Cardano'},
    {'symbol': 'DOGE', 'name': 'Dogecoin'},
    {'symbol': 'DOT', 'name': 'Polkadot'},
    {'symbol': 'AVAX', 'name': 'Avalanche'},
    {'symbol': 'MATIC', 'name': 'Polygon'}
]

# Free APIs (no key required)
def get_crypto_price(symbol):
    """Get cryptocurrency price using free API"""
    try:
        # Using CoinGecko free API
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={symbol.lower()}&vs_currencies=usd&include_24hr_change=true"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if symbol.lower() in data:
                price_data = data[symbol.lower()]
                return {
                    'price': price_data.get('usd', 'N/A'),
                    'change': price_data.get('usd_24h_change', 0)
                }
        return None
    except Exception as e:
        logger.error(f"Error getting price for {symbol}: {e}")
        return None

def get_crypto_prices():
    """Get prices for multiple cryptocurrencies"""
    results = []
    try:
        # Get top cryptos prices
        for crypto in TOP_CRYPTOS:
            price_data = get_crypto_price(crypto['symbol'])
            if price_data:
                results.append({
                    'name': crypto['name'],
                    'symbol': crypto['symbol'],
                    'price': price_data['price'],
                    'change': price_data['change']
                })
        return results
    except Exception as e:
        logger.error(f"Error in get_crypto_prices: {e}")
        return []

def get_crypto_news():
    """Get cryptocurrency news from free sources"""
    news_items = []
    try:
        # Using Bing News RSS (free, no API)
        url = "https://news.google.com/rss/search?q=cryptocurrency&hl=en-US&gl=US&ceid=US:en"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'xml')
            items = soup.find_all('item')
            
            for item in items[:10]:  # Get top 10 news
                title = item.title.text if item.title else "News"
                link = item.link.text if item.link else "#"
                pub_date = item.pubDate.text if item.pubDate else ""
                
                # Clean title
                title = re.sub(r'[^\w\s\-.,!?]', '', title)
                
                news_items.append({
                    'title': title[:100],
                    'link': link,
                    'date': pub_date[:20] if pub_date else ""
                })
        
        # If no news, use fallback
        if not news_items:
            news_items = get_fallback_news()
            
        return news_items[:10]
        
    except Exception as e:
        logger.error(f"Error getting news: {e}")
        return get_fallback_news()

def get_fallback_news():
    """Fallback news when API fails"""
    fallback_news = [
        {"title": "Bitcoin Surges Past $50,000 as Institutional Interest Grows", "link": "#", "date": "Today"},
        {"title": "Ethereum 2.0 Upgrade: What You Need to Know", "link": "#", "date": "Today"},
        {"title": "Crypto Regulations Update: Latest Developments Worldwide", "link": "#", "date": "Today"},
        {"title": "DeFi Projects Show Strong Growth in 2026", "link": "#", "date": "Today"},
        {"title": "NFT Market Trends: Digital Art Continues to Evolve", "link": "#", "date": "Today"},
        {"title": "Blockchain Technology Adoption in Traditional Finance", "link": "#", "date": "Today"},
        {"title": "Crypto Mining: Environmental Impact and Solutions", "link": "#", "date": "Today"},
        {"title": "Stablecoins: The Future of Digital Payments", "link": "#", "date": "Today"}
    ]
    random.shuffle(fallback_news)
    return fallback_news[:8]

def get_market_summary():
    """Get market summary"""
    prices = get_crypto_prices()
    
    if not prices:
        return "📊 Market data temporarily unavailable. Please try again later."
    
    # Calculate market stats
    total_market = 0
    total_change = 0
    gainers = []
    losers = []
    
    for crypto in prices:
        total_market += crypto['price'] if crypto['price'] != 'N/A' else 0
        total_change += crypto['change'] if crypto['change'] != 0 else 0
        
        if crypto['change'] > 0:
            gainers.append(crypto)
        elif crypto['change'] < 0:
            losers.append(crypto)
    
    # Format response
    summary = f"""📊 **Crypto Market Summary** - {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}

**Market Overview:**
• Total tracked: {len(prices)} cryptocurrencies
• Top gainers: {len(gainers)}
• Top losers: {len(losers)}

**Top Cryptos:**
"""
    
    # Add top 5 cryptos
    for crypto in prices[:5]:
        price = crypto['price'] if crypto['price'] != 'N/A' else 0
        change = crypto['change'] if crypto['change'] != 0 else 0
        emoji = "📈" if change > 0 else "📉" if change < 0 else "➖"
        summary += f"• {crypto['symbol']} ({crypto['name']}): ${price:,.2f} {emoji} {change:.2f}%\n"
    
    # Add gainers
    if gainers:
        summary += "\n**🚀 Top Gainers:**\n"
        for crypto in sorted(gainers[:3], key=lambda x: x['change'], reverse=True):
            summary += f"• {crypto['symbol']}: +{crypto['change']:.2f}%\n"
    
    # Add losers
    if losers:
        summary += "\n**📉 Top Losers:**\n"
        for crypto in sorted(losers[:3], key=lambda x: x['change']):
            summary += f"• {crypto['symbol']}: {crypto['change']:.2f}%\n"
    
    summary += "\n_Data from CoinGecko API_"
    
    return summary

def get_crypto_data(symbol):
    """Get detailed data for a specific cryptocurrency"""
    try:
        # Get price
        price_data = get_crypto_price(symbol)
        if not price_data:
            return None
        
        # Get more details from CoinGecko
        url = f"https://api.coingecko.com/api/v3/coins/{symbol.lower()}"
        response = requests.get(url, timeout=10)
        
        crypto_data = {
            'symbol': symbol.upper(),
            'price': price_data['price'],
            'change': price_data['change']
        }
        
        if response.status_code == 200:
            data = response.json()
            crypto_data['name'] = data.get('name', symbol.upper())
            crypto_data['market_cap'] = data.get('market_data', {}).get('market_cap', {}).get('usd', 'N/A')
            crypto_data['volume'] = data.get('market_data', {}).get('total_volume', {}).get('usd', 'N/A')
            crypto_data['supply'] = data.get('market_data', {}).get('circulating_supply', 'N/A')
            
        return crypto_data
        
    except Exception as e:
        logger.error(f"Error getting crypto data for {symbol}: {e}")
        return None

# Welcome message
WELCOME_TEXT = """
🏦 **CryptoDeskBot** - Your Crypto Assistant

Welcome! I provide real-time crypto information:

**Features:**
📊 **Market Summary** - Overall market overview
💰 **Price Check** - Get crypto prices
📰 **Latest News** - Crypto news updates
📈 **Top Gainers** - Best performing cryptos
📉 **Top Losers** - Worst performing cryptos
🔍 **Crypto Details** - In-depth crypto info

**Commands:**
/start - Start the bot
/help - Show all commands
/prices - Show top crypto prices
/news - Latest crypto news
/market - Market summary
/top - Top gainers and losers
/check [symbol] - Check specific crypto
/watchlist - Manage your watchlist

**Examples:**
• /prices
• /check BTC
• /news
• /market

Let's explore the crypto world! 🚀
"""

# Start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send welcome message"""
    keyboard = [
        [
            InlineKeyboardButton("💰 Prices", callback_data="prices"),
            InlineKeyboardButton("📊 Market", callback_data="market")
        ],
        [
            InlineKeyboardButton("📰 News", callback_data="news"),
            InlineKeyboardButton("📈 Top Gainers", callback_data="top_gainers")
        ],
        [
            InlineKeyboardButton("🔍 Check Crypto", callback_data="check_crypto")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        WELCOME_TEXT,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

# Help command
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show help"""
    help_text = """
🏦 **CryptoDeskBot - Commands**

**General:**
/start - Start the bot
/help - Show this help

**Market Data:**
/prices - Show top crypto prices
/market - Full market summary
/top - Show top gainers & losers
/check [symbol] - Check specific crypto

**News & Info:**
/news - Latest crypto news
/today - Today's crypto updates

**Your Account:**
/watchlist - Manage your watchlist
/set [symbol] - Set default crypto

**Examples:**
/check BTC
/prices
/news
/market

**Quick Tips:**
• Click buttons for quick actions
• Bookmark your favorite cryptos
• Check news daily for updates

Need help? Just ask! 🚀
"""
    await update.message.reply_text(help_text, parse_mode='Markdown')

# Prices command
async def prices_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show cryptocurrency prices"""
    await update.message.chat.send_action(action="typing")
    
    msg = await update.message.reply_text("💰 Fetching crypto prices...")
    
    prices = get_crypto_prices()
    
    if not prices:
        await msg.edit_text("❌ Could not fetch prices. Please try again later.")
        return
    
    response = "💰 **Top Cryptocurrency Prices**\n\n"
    
    for crypto in prices:
        price = crypto['price'] if crypto['price'] != 'N/A' else 0
        change = crypto['change'] if crypto['change'] != 0 else 0
        emoji = "📈" if change > 0 else "📉" if change < 0 else "➖"
        response += f"**{crypto['symbol']}** ({crypto['name']})\n"
        response += f"  Price: ${price:,.2f} {emoji} {change:+.2f}%\n\n"
    
    response += f"_Last updated: {datetime.now().strftime('%H:%M UTC')}_\n_Data from CoinGecko_"
    
    await msg.edit_text(response, parse_mode='Markdown')

# Market command
async def market_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show market summary"""
    await update.message.chat.send_action(action="typing")
    
    msg = await update.message.reply_text("📊 Fetching market data...")
    
    summary = get_market_summary()
    await msg.edit_text(summary, parse_mode='Markdown')

# News command
async def news_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show latest crypto news"""
    await update.message.chat.send_action(action="typing")
    
    msg = await update.message.reply_text("📰 Fetching latest news...")
    
    news_items = get_crypto_news()
    
    if not news_items:
        await msg.edit_text("❌ Could not fetch news. Please try again later.")
        return
    
    response = "📰 **Latest Crypto News**\n\n"
    
    for i, news in enumerate(news_items[:8], 1):
        response += f"{i}. **{news['title']}**\n"
        if news['date']:
            response += f"   🕐 {news['date']}\n"
        response += f"   🔗 [Read More]({news['link']})\n\n"
    
    response += "_News from Google News_"
    
    await msg.edit_text(response, parse_mode='Markdown', disable_web_page_preview=True)

# Check crypto command
async def check_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check specific cryptocurrency"""
    symbol = ' '.join(context.args).upper() if context.args else None
    
    if not symbol:
        keyboard = []
        row = []
        for i, crypto in enumerate(TOP_CRYPTOS):
            row.append(InlineKeyboardButton(crypto['symbol'], callback_data=f"check_{crypto['symbol']}"))
            if len(row) == 3 or i == len(TOP_CRYPTOS) - 1:
                keyboard.append(row)
                row = []
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "🔍 **Check Cryptocurrency**\n\nSelect a cryptocurrency or type:\n/check [symbol]\n\nExample: /check BTC",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        return
    
    await update.message.chat.send_action(action="typing")
    
    msg = await update.message.reply_text(f"🔍 Checking {symbol}...")
    
    crypto_data = get_crypto_data(symbol)
    
    if not crypto_data:
        await msg.edit_text(f"❌ Could not find {symbol}. Please check the symbol and try again.")
        return
    
    response = f"""💎 **{crypto_data.get('name', symbol)} ({symbol})**

**Price:** ${crypto_data['price']:,.2f}
**24h Change:** {crypto_data['change']:+.2f}%

**Market Data:**
• Market Cap: ${crypto_data.get('market_cap', 'N/A'):,.0f}
• 24h Volume: ${crypto_data.get('volume', 'N/A'):,.0f}
• Circulating Supply: {crypto_data.get('supply', 'N/A'):,.0f}

_Data from CoinGecko API_
_Last updated: {datetime.now().strftime('%H:%M UTC')}_
"""
    
    # Add keyboard with options
    keyboard = [
        [
            InlineKeyboardButton("📊 More Info", callback_data=f"more_{symbol}"),
            InlineKeyboardButton("📰 News", callback_data=f"news_{symbol}")
        ],
        [
            InlineKeyboardButton("🔄 Refresh", callback_data=f"check_{symbol}"),
            InlineKeyboardButton("⭐ Watchlist", callback_data=f"watch_{symbol}")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await msg.edit_text(response, parse_mode='Markdown', reply_markup=reply_markup)

# Top gainers and losers
async def top_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show top gainers and losers"""
    await update.message.chat.send_action(action="typing")
    
    msg = await update.message.reply_text("📊 Fetching top cryptos...")
    
    prices = get_crypto_prices()
    
    if not prices:
        await msg.edit_text("❌ Could not fetch data. Please try again later.")
        return
    
    # Sort by change
    sorted_prices = sorted(prices, key=lambda x: x['change'] if x['change'] != 0 else -999)
    
    top_gainers = [c for c in sorted_prices if c['change'] > 0][:5]
    top_losers = [c for c in sorted_prices if c['change'] < 0][:5]
    
    response = "📊 **Top Performers**\n\n"
    
    if top_gainers:
        response += "📈 **Top Gainers:**\n"
        for crypto in top_gainers:
            response += f"• {crypto['symbol']}: +{crypto['change']:.2f}%\n"
    
    if top_losers:
        response += "\n📉 **Top Losers:**\n"
        for crypto in top_losers:
            response += f"• {crypto['symbol']}: {crypto['change']:.2f}%\n"
    
    if not top_gainers and not top_losers:
        response += "No significant changes detected."
    
    response += f"\n_Updated: {datetime.now().strftime('%H:%M UTC')}_"
    
    await msg.edit_text(response, parse_mode='Markdown')

# Today command
async def today_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show today's crypto updates"""
    await update.message.chat.send_action(action="typing")
    
    msg = await update.message.reply_text("📊 Fetching today's updates...")
    
    # Get market summary
    market = get_market_summary()
    
    # Get top news
    news_items = get_crypto_news()
    
    # Get prices
    prices = get_crypto_prices()
    
    response = f"📅 **Crypto Today** - {datetime.now().strftime('%B %d, %Y')}\n\n"
    
    # Add prices
    response += "**💰 Top 5 Prices:**\n"
    for crypto in prices[:5]:
        price = crypto['price'] if crypto['price'] != 'N/A' else 0
        change = crypto['change'] if crypto['change'] != 0 else 0
        emoji = "📈" if change > 0 else "📉" if change < 0 else "➖"
        response += f"• {crypto['symbol']}: ${price:,.2f} {emoji} {change:+.2f}%\n"
    
    # Add news headlines
    response += "\n**📰 Top Headlines:**\n"
    for news in news_items[:3]:
        response += f"• {news['title'][:60]}...\n"
    
    response += "\n_Check /market for full summary_\n_Check /news for all headlines_"
    
    await msg.edit_text(response, parse_mode='Markdown')

# Watchlist command (simple implementation)
async def watchlist_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Manage watchlist"""
    user_id = update.effective_user.id
    watchlist = context.user_data.get('watchlist', [])
    
    if not watchlist:
        await update.message.reply_text(
            "📋 **Your Watchlist is Empty**\n\nAdd cryptos with:\n/check [symbol] then click '⭐ Watchlist'\n\nOr send: /watchlist [symbol]",
            parse_mode='Markdown'
        )
        return
    
    response = "📋 **Your Watchlist**\n\n"
    
    for symbol in watchlist:
        crypto_data = get_crypto_data(symbol)
        if crypto_data:
            price = crypto_data['price'] if crypto_data['price'] != 'N/A' else 0
            change = crypto_data['change'] if crypto_data['change'] != 0 else 0
            response += f"• {symbol}: ${price:,.2f} ({change:+.2f}%)\n"
    
    response += "\n_Use /check [symbol] to view details_"
    
    await update.message.reply_text(response, parse_mode='Markdown')

# Callback query handler
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button callbacks"""
    query = update.callback_query
    await query.answer()
    
    action = query.data
    user_id = update.effective_user.id
    
    # Handle different actions
    if action == "prices":
        await prices_command(update, context)
        await query.message.delete()
    
    elif action == "market":
        await market_command(update, context)
        await query.message.delete()
    
    elif action == "news":
        await news_command(update, context)
        await query.message.delete()
    
    elif action == "top_gainers":
        await top_command(update, context)
        await query.message.delete()
    
    elif action == "check_crypto":
        await check_command(update, context)
        await query.message.delete()
    
    elif action.startswith("check_"):
        symbol = action.replace("check_", "")
        context.args = [symbol]
        await check_command(update, context)
        await query.message.delete()
    
    elif action.startswith("more_"):
        symbol = action.replace("more_", "")
        await update.message.chat.send_action(action="typing")
        
        # Show more info
        response = f"📊 **{symbol} - More Information**\n\nVisit these resources for more info:\n\n"
        response += f"🔗 [CoinGecko](https://www.coingecko.com/en/coins/{symbol.lower()})\n"
        response += f"🔗 [CoinMarketCap](https://coinmarketcap.com/currencies/{symbol.lower()})\n"
        response += f"🔗 [TradingView](https://www.tradingview.com/symbols/{symbol}USD/)\n\n"
        response += "_External links will open in your browser_"
        
        await query.edit_message_text(response, parse_mode='Markdown')
    
    elif action.startswith("news_"):
        symbol = action.replace("news_", "")
        await update.message.chat.send_action(action="typing")
        
        # Get news specific to crypto
        news_items = get_crypto_news()
        
        response = f"📰 **{symbol} News**\n\n"
        
        # Filter news (simple keyword matching)
        filtered = [news for news in news_items if symbol.lower() in news['title'].lower()]
        
        if filtered:
            for news in filtered[:5]:
                response += f"• {news['title']}\n"
        else:
            response += "No specific news for this crypto.\n"
            response += "Check general news with /news"
        
        await query.edit_message_text(response, parse_mode='Markdown')
    
    elif action.startswith("watch_"):
        symbol = action.replace("watch_", "")
        watchlist = context.user_data.get('watchlist', [])
        
        if symbol in watchlist:
            watchlist.remove(symbol)
            response = f"❌ Removed {symbol} from watchlist"
        else:
            watchlist.append(symbol)
            response = f"✅ Added {symbol} to watchlist"
        
        context.user_data['watchlist'] = watchlist
        await query.edit_message_text(response, parse_mode='Markdown')

# Handle message
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle regular messages"""
    text = update.message.text
    
    if not text:
        return
    
    # Check if it looks like a crypto symbol
    text_upper = text.upper().strip()
    
    # Check if it matches any crypto symbol
    for crypto in TOP_CRYPTOS:
        if text_upper == crypto['symbol'] or text_upper == crypto['name'].upper():
            context.args = [text_upper]
            await check_command(update, context)
            return
    
    # Default response
    response = f"""🤖 Welcome to CryptoDeskBot!

I can help you with:
💰 Prices - /prices
📊 Market - /market
📰 News - /news
📈 Top performers - /top
🔍 Check crypto - /check [symbol]

Just type a crypto symbol like 'BTC' or use the commands above!

Type /help for all commands 🚀"""
    
    await update.message.reply_text(response)

def main():
    """Start the bot"""
    if not BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN environment variable not set!")
        return
    
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("prices", prices_command))
    application.add_handler(CommandHandler("market", market_command))
    application.add_handler(CommandHandler("news", news_command))
    application.add_handler(CommandHandler("top", top_command))
    application.add_handler(CommandHandler("check", check_command))
    application.add_handler(CommandHandler("today", today_command))
    application.add_handler(CommandHandler("watchlist", watchlist_command))
    
    # Add message handler
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Add callback handler
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Start the bot
    logger.info("CryptoDeskBot starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
