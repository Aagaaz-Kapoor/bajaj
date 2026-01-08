from flask import Flask, jsonify, request
import json
import uuid
from datetime import datetime

app = Flask(__name__)

# Sample data
instruments = [
    {"symbol": "RELIANCE", "name": "Reliance Industries", "exchange": "NSE", "instrumentType": "EQUITY", "lastTradedPrice": 2450.50},
    {"symbol": "TCS", "name": "Tata Consultancy Services", "exchange": "NSE", "instrumentType": "EQUITY", "lastTradedPrice": 3250.75},
    {"symbol": "INFY", "name": "Infosys Ltd", "exchange": "NSE", "instrumentType": "EQUITY", "lastTradedPrice": 1500.25},
    {"symbol": "HDFCBANK", "name": "HDFC Bank Ltd", "exchange": "NSE", "instrumentType": "EQUITY", "lastTradedPrice": 1650.30},
    {"symbol": "ICICIBANK", "name": "ICICI Bank Ltd", "exchange": "NSE", "instrumentType": "EQUITY", "lastTradedPrice": 920.45}
]

# Storage for orders and trades
orders_db = []
trades_db = []

@app.route('/')
def home():
    return jsonify({
        "message": "Trading API SDK - Bajaj Broking",
        "status": "active",
        "endpoints": {
            "GET /api/v1/instruments": "List all instruments",
            "POST /api/v1/orders": "Place new order",
            "GET /api/v1/orders/<order_id>": "Get order status",
            "GET /api/v1/trades": "Get executed trades",
            "GET /api/v1/portfolio": "Get portfolio holdings"
        }
    })

@app.route('/api/v1/instruments', methods=['GET'])
def get_instruments():
    """Get all tradable instruments"""
    return jsonify({
        "success": True,
        "data": instruments,
        "count": len(instruments)
    })

@app.route('/api/v1/orders', methods=['POST'])
def place_order():
    """Place a new buy/sell order"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data:
            return jsonify({"success": False, "error": "Request body is required"}), 400
        
        required_fields = ['symbol', 'orderType', 'orderStyle', 'quantity']
        for field in required_fields:
            if field not in data:
                return jsonify({"success": False, "error": f"{field} is required"}), 400
        
        symbol = data['symbol'].upper()
        order_type = data['orderType'].upper()
        order_style = data['orderStyle'].upper()
        quantity = data['quantity']
        price = data.get('price')
        
        # Validate symbol exists
        instrument = next((i for i in instruments if i['symbol'] == symbol), None)
        if not instrument:
            return jsonify({"success": False, "error": f"Instrument {symbol} not found"}), 400
        
        # Validate quantity
        if quantity <= 0:
            return jsonify({"success": False, "error": "Quantity must be greater than 0"}), 400
        
        # Validate order type
        if order_type not in ['BUY', 'SELL']:
            return jsonify({"success": False, "error": "Order type must be BUY or SELL"}), 400
        
        # Validate order style
        if order_style not in ['MARKET', 'LIMIT']:
            return jsonify({"success": False, "error": "Order style must be MARKET or LIMIT"}), 400
        
        # Validate price for LIMIT orders
        if order_style == 'LIMIT' and (price is None or price <= 0):
            return jsonify({"success": False, "error": "Price is required and must be > 0 for LIMIT orders"}), 400
        
        # Create order
        order_id = str(uuid.uuid4())[:8]
        order = {
            "orderId": order_id,
            "symbol": symbol,
            "orderType": order_type,
            "orderStyle": order_style,
            "quantity": quantity,
            "price": price,
            "status": "NEW",
            "userId": "user_001",
            "createdAt": datetime.now().isoformat(),
            "updatedAt": datetime.now().isoformat(),
            "executedPrice": None,
            "executedQuantity": 0
        }
        
        # Execute order based on type
        current_price = instrument['lastTradedPrice']
        
        if order_style == "MARKET":
            # Market order executes immediately
            order['status'] = "EXECUTED"
            order['executedPrice'] = current_price
            order['executedQuantity'] = quantity
            order['updatedAt'] = datetime.now().isoformat()
            
            # Record trade
            trade = {
                "tradeId": str(uuid.uuid4())[:8],
                "orderId": order_id,
                "symbol": symbol,
                "tradeType": order_type,
                "quantity": quantity,
                "price": current_price,
                "timestamp": datetime.now().isoformat()
            }
            trades_db.append(trade)
            
        elif order_style == "LIMIT":
            # Limit order - check if price condition met
            if (order_type == "BUY" and price >= current_price) or \
               (order_type == "SELL" and price <= current_price):
                order['status'] = "EXECUTED"
                order['executedPrice'] = current_price
                order['executedQuantity'] = quantity
                order['updatedAt'] = datetime.now().isoformat()
                
                # Record trade
                trade = {
                    "tradeId": str(uuid.uuid4())[:8],
                    "orderId": order_id,
                    "symbol": symbol,
                    "tradeType": order_type,
                    "quantity": quantity,
                    "price": current_price,
                    "timestamp": datetime.now().isoformat()
                }
                trades_db.append(trade)
            else:
                order['status'] = "PLACED"
        
        # Save order
        orders_db.append(order)
        
        return jsonify({
            "success": True,
            "message": "Order placed successfully",
            "data": order
        }), 201
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/v1/orders/<order_id>', methods=['GET'])
def get_order_status(order_id):
    """Get order status by order ID"""
    order = next((o for o in orders_db if o['orderId'] == order_id), None)
    
    if not order:
        return jsonify({"success": False, "error": "Order not found"}), 404
    
    return jsonify({
        "success": True,
        "data": order
    })

@app.route('/api/v1/trades', methods=['GET'])
def get_trades():
    """Get all executed trades for the user"""
    user_trades = [t for t in trades_db]
    
    return jsonify({
        "success": True,
        "data": user_trades,
        "count": len(user_trades)
    })

@app.route('/api/v1/portfolio', methods=['GET'])
def get_portfolio():
    """Get current portfolio holdings"""
    # Calculate holdings from trades
    holdings = {}
    
    for trade in trades_db:
        symbol = trade['symbol']
        if symbol not in holdings:
            holdings[symbol] = {
                'total_quantity': 0,
                'total_cost': 0.0,
                'buy_quantity': 0
            }
        
        if trade['tradeType'] == 'BUY':
            holdings[symbol]['total_quantity'] += trade['quantity']
            holdings[symbol]['total_cost'] += trade['quantity'] * trade['price']
            holdings[symbol]['buy_quantity'] += trade['quantity']
        elif trade['tradeType'] == 'SELL':
            holdings[symbol]['total_quantity'] -= trade['quantity']
    
    # Calculate portfolio
    portfolio = []
    total_investment = 0
    total_current_value = 0
    
    for symbol, data in holdings.items():
        if data['total_quantity'] > 0:
            instrument = next((i for i in instruments if i['symbol'] == symbol), None)
            if instrument:
                avg_price = data['total_cost'] / data['buy_quantity'] if data['buy_quantity'] > 0 else 0
                current_price = instrument['lastTradedPrice']
                current_value = data['total_quantity'] * current_price
                
                holding = {
                    "symbol": symbol,
                    "quantity": data['total_quantity'],
                    "averagePrice": round(avg_price, 2),
                    "currentPrice": current_price,
                    "currentValue": round(current_value, 2),
                    "totalInvestment": round(data['total_cost'], 2),
                    "pnl": round(current_value - data['total_cost'], 2)
                }
                
                portfolio.append(holding)
                total_investment += data['total_cost']
                total_current_value += current_value
    
    return jsonify({
        "success": True,
        "data": portfolio,
        "summary": {
            "totalHoldings": len(portfolio),
            "totalInvestment": round(total_investment, 2),
            "totalCurrentValue": round(total_current_value, 2),
            "totalPnL": round(total_current_value - total_investment, 2),
            "totalReturnPercentage": round(((total_current_value - total_investment) / total_investment * 100) if total_investment > 0 else 0, 2)
        }
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({"success": False, "error": "Endpoint not found"}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"success": False, "error": "Method not allowed"}), 405

if __name__ == '__main__':
    print("""
    ==============================================
        TRADING API SDK - Bajaj Broking
    ==============================================
    Starting server on http://localhost:5000
    
    Available Endpoints:
    GET  /                       - API information
    GET  /api/v1/instruments     - List all instruments
    POST /api/v1/orders          - Place new order
    GET  /api/v1/orders/{id}     - Check order status
    GET  /api/v1/trades          - View executed trades
    GET  /api/v1/portfolio       - Portfolio holdings
    
    Sample Commands:
    curl http://localhost:5000/api/v1/instruments
    curl -X POST http://localhost:5000/api/v1/orders -H "Content-Type: application/json" -d '{"symbol":"RELIANCE","orderType":"BUY","orderStyle":"MARKET","quantity":10}'
    
    Press CTRL+C to stop the server
    ==============================================
    """)
    app.run(debug=True, host='0.0.0.0', port=5000)