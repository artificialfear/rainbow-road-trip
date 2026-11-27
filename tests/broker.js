// Local MQTT-over-WebSocket broker for tests: node broker.js <port>
const aedes = require('aedes')();
const http = require('http');
const ws = require('websocket-stream');
const port = +process.argv[2] || 8883;
const server = http.createServer();
ws.createServer({server}, aedes.handle);
server.listen(port, () => console.log('broker on', port));
