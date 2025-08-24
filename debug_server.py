// Add this debug code to your trading dashboard template
// Replace the existing WebSocket initialization with this enhanced version:

function initializeWebSocket() {
    try {
        console.log('🔌 Initializing WebSocket connection...');
        socket = io();
        
        socket.on('connect', function() {
            console.log('✅ WebSocket connected successfully');
            wsConnected = true;
            updateStatus('ws', 'connected', 'Live');
            document.getElementById('wsStatusIndicator').textContent = 'WebSocket: Connected';
            
            // Request initial data
            socket.emit('request_refresh');
        });
        
        socket.on('market_data', function(data) {
            console.log('📡 LIVE MARKET DATA RECEIVED:');
            console.log('  - Timestamp:', data.timestamp);
            console.log('  - Stocks count:', data.stocks ? data.stocks.length : 0);
            console.log('  - Indices count:', data.indices ? data.indices.length : 0);
            console.log('  - Sample stock data:', data.stocks ? data.stocks[0] : 'No stocks');
            
            if (data.stocks && data.stocks.length > 0) {
                // Check if prices are actually different
                const hasRealChanges = data.stocks.some(stock => 
                    Math.abs(stock.change || 0) > 0.001
                );
                console.log('  - Has real price changes:', hasRealChanges);
                
                displayEnhancedStocks(data.stocks);
            }
            
            if (data.indices) {
                updateMarketIndices(data.indices);
            }
        });
        
        socket.on('status', function(data) {
            console.log('📊 WebSocket status update:', data);
            updateWSStatus(data);
        });
        
        socket.on('error', function(error) {
            console.error('🚨 WebSocket error:', error);
            document.getElementById('wsStatusIndicator').textContent = `WebSocket: Error - ${error}`;
        });
        
        socket.on('disconnect', function(reason) {
            console.log('🔌 WebSocket disconnected:', reason);
            wsConnected = false;
            updateStatus('ws', 'disconnected', 'Offline');
            document.getElementById('wsStatusIndicator').textContent = `WebSocket: Disconnected (${reason})`;
            
            // Auto-reconnect after 5 seconds
            setTimeout(() => {
                if (!wsConnected) {
                    console.log('🔄 Attempting WebSocket reconnection...');
                    socket.connect();
                }
            }, 5000);
        });
        
        // Force data refresh every 15 seconds via WebSocket
        setInterval(() => {
            if (wsConnected) {
                console.log('🔄 Requesting fresh data via WebSocket...');
                socket.emit('request_refresh');
            }
        }, 15000);
        
    } catch (error) {
        console.error('❌ WebSocket initialization failed:', error);
        document.getElementById('wsStatusIndicator').textContent = 'WebSocket: Failed to initialize';
    }
}

// Enhanced auto-refresh function
async function loadAllDataWithDebug() {
    console.log('🔄 === LOADING ALL DATA ===');
    console.log('⏰ Current time:', new Date().toISOString());
    console.log('🏢 Market should be open:', isMarketHours());
    
    if (isLoading) {
        console.log('⚠️ Already loading, skipping...');
        return;
    }
    
    isLoading = true;
    const startTime = Date.now();

    try {
        // Check server status first
        console.log('1️⃣ Checking server status...');
        const statusResponse = await fetch('/api/status');
        const statusData = await statusResponse.json();
        console.log('📊 Server status:', statusData);

        // Load stocks with detailed logging
        console.log('2️⃣ Loading enhanced stock data...');
        const stocksResponse = await fetch('/api/stocks?' + Date.now()); // Cache buster
        
        if (!stocksResponse.ok) {
            throw new Error(`API returned ${stocksResponse.status}`);
        }
        
        const stocksData = await stocksResponse.json();
        console.log('📈 Stock data received:');
        console.log('  - Status:', stocksData.status);
        console.log('  - Count:', stocksData.count);
        console.log('  - Last update:', stocksData.last_update);
        console.log('  - Market status:', stocksData.market_status);
        
        if (stocksData.data && stocksData.data.length > 0) {
            // Analyze if data is actually changing
            const priceChanges = stocksData.data.map(s => s.change || 0);
            const hasMovement = priceChanges.some(change => Math.abs(change) > 0.001);
            console.log('  - Price changes:', priceChanges);
            console.log('  - Has real movement:', hasMovement);
            
            displayEnhancedStocks(stocksData.data);
            updateMarketStats(stocksData);
            
            if (!hasMovement) {
                console.warn('⚠️ ALL PRICES SHOWING 0% CHANGE - POSSIBLE ISSUES:');
                console.warn('  1. Markets might be closed');
                console.warn('  2. Data source not updating');
                console.warn('  3. Token permissions limited');
                console.warn('  4. Rate limiting in effect');
            }
        }

        // Load other data
        console.log('3️⃣ Loading indices...');
        await loadMarketIndices();
        
        console.log('4️⃣ Loading signals...');
        await loadTradingSignals();

        updateStatus('api', 'connected', 'Working');
        console.log(`✅ Data load complete in ${Date.now() - startTime}ms`);
        
    } catch (error) {
        console.error('❌ Data loading failed:', error);
        console.error('Error details:', {
            message: error.message,
            stack: error.stack
        });
        updateStatus('api', 'disconnected', 'Failed');
    } finally {
        isLoading = false;
    }
}

// Market hours check
function isMarketHours() {
    const now = new Date();
    const istTime = new Date(now.toLocaleString("en-US", {timeZone: "Asia/Kolkata"}));
    const hour = istTime.getHours();
    const minute = istTime.getMinutes();
    const day = istTime.getDay(); // 0 = Sunday, 6 = Saturday
    
    // Market hours: 9:15 AM to 3:30 PM IST, Monday to Friday
    const isWeekday = day >= 1 && day <= 5;
    const isMarketTime = (hour > 9 || (hour === 9 && minute >= 15)) && 
                         (hour < 15 || (hour === 15 && minute <= 30));
    
    console.log(`🕐 IST Time: ${istTime.toTimeString()}, Weekday: ${isWeekday}, Market Hours: ${isMarketTime}`);
    return isWeekday && isMarketTime;
}

// Replace the existing interval with this enhanced version
clearInterval(window.refreshInterval); // Clear any existing interval

window.refreshInterval = setInterval(() => {
    console.log('⏰ Auto-refresh triggered');
    loadAllDataWithDebug();
}, 30000); // Every 30 seconds

// Force immediate refresh with debug
console.log('🚀 Starting enhanced debug mode...');
loadAllDataWithDebug();