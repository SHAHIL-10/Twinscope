const express = require('express');
const http = require('http');
const socketIo = require('socket.io');
const socketConfig = require('./socket');

const app = express();
const server = http.createServer(app);
const io = socketIo(server);

// Middleware
app.use(express.json());
app.use(express.static('frontend'));

// Socket.IO configuration
socketConfig(io);

// Start the server
const PORT = process.env.PORT || 3000;
server.listen(PORT, () => {
    console.log(`Server is running on port ${PORT}`);
});