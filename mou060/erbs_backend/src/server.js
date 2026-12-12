import { createServer } from "node:http";
import { createApp } from "./app.js";
import { connectDatabase, disconnectDatabase } from "./config/database.js";
import { env } from "./config/env.js";

const app = createApp();
await connectDatabase();

const server = createServer(app);

server.listen(env.PORT, () => {
  console.log(`EBRS API listening on port ${env.PORT}`);
});

async function shutdown() {
  await new Promise((resolve, reject) => {
    server.close((error) => (error ? reject(error) : resolve()));
  });
  await disconnectDatabase();
}

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.once(signal, () => {
    shutdown().catch((error) => {
      console.error("Failed to shut down cleanly", error.message);
      process.exitCode = 1;
    });
  });
}
