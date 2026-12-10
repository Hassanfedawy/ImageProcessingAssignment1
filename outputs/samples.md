# Sample questions: retrieved context and agent traces


## Docs only (CSP)

### Turn 1: My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?

**Vector DB context (top 3 per search query, cosine distance):**

- query: `Content Security Policy CSP fetch external backend API Discord Activity Embedded App SDK`
  - `activities\building-an-activity.mdx` / Introduction > Step 5: Authorizing & authenticating users > Calling external resources from your activity (d=0.1884)
    > Building Your First Activity in Discord > Introduction > Step 5: Authorizing & authenticating users > Calling external resources from your activity
    > 
    > Before we call your backend activity server, we need to be aware of the Discord proxy and understand how to avoid any Content Security Policy (CSP) issues.
    > 
    > Learn more about this topic in the guides for Constructing a Full URL and Using External Resources.
  - `activities\development-guides\networking.mdx` / Activity Proxy Considerations > Using External Resources (d=0.2175)
    > Networking > Activity Proxy Considerations > Using External Resources
    > 
    > Activities in Discord are "sandboxed" via a Discord proxy. This is done to hide the users' IP addresses as well as block URLs from known malicious endpoints. To achieve this, the Discord Developer Portal has a section for configuring URL Mappings for your application.
    > 
    > One edge-case of URL mappings is that third-party NPM modules or other resources may reference external (non-sandboxed) urls.
    > 
   ...[truncated]
  - `activities\overview.mdx` / Developing Activities > Embedded App SDK (d=0.2259)
    > Activities Overview > Developing Activities > Embedded App SDK
    > 
    > The Embedded App SDK handles all of the communication between Discord and your app, making it easier to do common tasks like managing connected users, supporting mobile clients, and debugging your Activity.
    > 
    > The Embedded App SDK offers different events and commands to handle the communication between Discord and your Activity, which are covered more below.
- query: `URL Mappings Discord Developer Portal Networking Activity Proxy Considerations`
  - `activities\development-guides\networking.mdx` / Activity Proxy Considerations > Using External Resources (d=0.1333)
    > Networking > Activity Proxy Considerations > Using External Resources
    > 
    > Activities in Discord are "sandboxed" via a Discord proxy. This is done to hide the users' IP addresses as well as block URLs from known malicious endpoints. To achieve this, the Discord Developer Portal has a section for configuring URL Mappings for your application.
    > 
    > One edge-case of URL mappings is that third-party NPM modules or other resources may reference external (non-sandboxed) urls.
    > 
   ...[truncated]
  - `activities\development-guides.mdx` / Local Development > Networking (d=0.1452)
    > Activity Development Guides Index > Local Development > Networking
    > 
    > Working with our Activity Proxy
    > 
    > Generate a full URL when working with network requests.
    > 
    > Allow network requests to external resources from inside the Discord proxy.
    > 
    > Keep things safe and secure in your Activity.
  - `activities\development-guides\local-development.mdx` / Run Your Application Locally > Running Your Application Through A Network Tunnel > URL Mapping (d=0.165)
    > Local Development > Run Your Application Locally > Running Your Application Through A Network Tunnel > URL Mapping
    > 
    > Activities in Discord are "sandboxed" via a Discord proxy. This is done to hide the users' IP addresses, your application's IP addresses, and to block URLs from known malicious endpoints. As an application owner, you can configure the proxy to allow network requests to external endpoints.
    > 
    > Because your application is "sandboxed", it will be unable to make ne ...[truncated]

**Agent trace:**

- tool call: `search_discord_docs` args=`{'query': 'Content Security Policy CSP fetch external backend API Discord Activity Embedded App SDK'}`
  - result: '[1] source=activities\\building-an-activity.mdx | section=Introduction > Step 5: Authorizing & authenticating users > Calling external resources from your activity | cosine_distance=0.1884\nBuilding Your First Activity in Discord > Introduction > Step 5: Authorizing & authenticating users > Calling external resources from your activity\n\nBefore we call your backend activity server, we need to be awar ...[truncated]'
- tool call: `search_discord_docs` args=`{'query': 'URL Mappings Discord Developer Portal Networking Activity Proxy Considerations'}`
  - result: '[1] source=activities\\development-guides\\networking.mdx | section=Activity Proxy Considerations > Using External Resources | cosine_distance=0.1333\nNetworking > Activity Proxy Considerations > Using External Resources\n\nActivities in Discord are "sandboxed" via a Discord proxy. This is done to hide the users\' IP addresses as well as block URLs from known malicious endpoints. To achieve this, the Di ...[truncated]'

**Final answer:**

### Why is this happening?

Discord Activities run inside an iframe that is sandboxed via the **Discord proxy** (routed through Cloudflare Workers) to hide user/app IP addresses and block requests to unverified or malicious endpoints. 

When your web app attempts to fetch data directly from an external backend API URL, the browser's Content Security Policy (CSP) blocks the request because direct external requests aren't permitted unless routed through your configured proxy paths.

---

### How do I fix it?

To allow network requests to external resources from inside your Activity, you need to configure **URL Mappings** in the Discord Developer Portal and, if needed, use the Embedded App SDK's `patchUrlMappings` utility.

#### Step 1: Configure URL Mappings in the Developer Portal
1. Go to the **Discord Developer Portal** and open your application's settings.
2. Navigate to the **URL Mappings** page under the **Activities** sidebar section.
3. Add a mapping specifying a prefix and your backend target. For example:
   * **PREFIX:** `/api`
   * **TARGET:** `your-backend-api.com`

Now, instead of fetching `https://your-backend-api.com/data`, you can make relative requests to `/api/data` through the Discord proxy.

#### Step 2: (Optional) Handle Third-Party Libraries with `patchUrlMappings`
If you are using a third-party library or an NPM module that hardcodes external URLs and cannot use relative paths easily, you can use the `patchUrlMappings` function from `@discord/embedded-app-sdk` to automatically rewrite network requests (`fetch`, `WebSocket`, and `XMLHttpRequest`) at runtime.

Example usage:

```javascript
import { patchUrlMappings } from '@discord/embedded-app-sdk';

const isProd = process.env.NODE_ENV === 'production';

async function setupApp() {
  if (isProd) {
    patchUrlMappings([{ prefix: '/api', target: 'your-backend-api.com' }]);
  }
  // Continue app initialization...
}
```
*(Note: `patchUrlMappings` modifies global fetch/XHR variables and should generally be used only when third-party libraries force direct external calls).*

Sources:
- `activities\development-guides\networking.mdx`
- `activities\building-an-activity.mdx`


## Docs only (Invalid Shard)

### Turn 1: What is the Gateway Close Event code for Invalid Shard, and can you reconnect?

**Vector DB context (top 3 per search query, cosine distance):**

- query: `Gateway Close Event Invalid Shard reconnect`
  - `topics\opcodes-and-status-codes.mdx` / Gateway (d=0.2576)
    > Opcodes and Status Codes > Gateway
    > 
    > In order to prevent broken reconnect loops, you should consider some close codes as a signal to stop reconnecting. This can be because your token expired, or your identification is invalid. This table explains what the application defined close codes for the gateway are, and which close codes you should not attempt to reconnect.
    > 
    > | Code | Description           | Explanation                                                                 ...[truncated]
  - `topics\opcodes-and-status-codes.mdx` / Gateway (d=0.2607)
    > Opcodes and Status Codes > Gateway
    > 
    > | Code | Description           | Explanation                                                                                                                                                                                                                                  | Reconnect |
    > |------|-----------------------|---------------------------------------------------------------------------------------------------------------------------------- ...[truncated]
  - `topics\opcodes-and-status-codes.mdx` / Gateway (d=0.276)
    > Opcodes and Status Codes > Gateway
    > 
    > ###### Gateway Close Event Codes
    > 
    > In order to prevent broken reconnect loops, you should consider some close codes as a signal to stop reconnecting. This can be because your token expired, or your identification is invalid. This table explains what the application defined close codes for the gateway are, and which close codes you should not attempt to reconnect.

**Agent trace:**

- tool call: `search_discord_docs` args=`{'query': 'Gateway Close Event Invalid Shard reconnect'}`
  - result: '[1] source=topics\\opcodes-and-status-codes.mdx | section=Gateway | cosine_distance=0.2576\nOpcodes and Status Codes > Gateway\n\nIn order to prevent broken reconnect loops, you should consider some close codes as a signal to stop reconnecting. This can be because your token expired, or your identification is invalid. This table explains what the application defined close codes for the gateway are, an ...[truncated]'

**Final answer:**

The Gateway Close Event code for **Invalid shard** is **`4010`** (Description: *You sent us an invalid shard when identifying.*). 

You should **not** attempt to reconnect (`Reconnect: false`).

Source: `topics\opcodes-and-status-codes.mdx`


## Time only

### Turn 1: What's today's date?

**Vector DB context (top 3 per search query, cosine distance):**

- (no retrieval performed for this question)

**Agent trace:**

- tool call: `get_time` args=`{'timezone': 'UTC'}`
  - result: 'Thursday, 2026-12-10 12:05:01 UTC (UTC+0000)'

**Final answer:**

Today's date is Thursday, December 10, 2026 (UTC).


## Both tools (2 turns, same thread)

### Turn 1: What are Linked Roles in Discord?

**Vector DB context (top 3 per search query, cosine distance):**

- query: `Linked Roles`
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / (page intro) (d=0.1645)
    > Configuring App Metadata for Linked Roles
    > 
    > Linked roles are a type of role in Discord that requires a user to connect to 3rd-party services and meet defined criteria. A role's criteria could just include the user connecting to that service, but it's often more narrow—like having a verified account, having certain stats, or having more than a certain number of followers.
    > 
    > Apps can define their own role connection metadata, which admins can use to configure linked roles in  ...[truncated]
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / Creating an app > Trying it out > Creating the linked role (d=0.2669)
    > Configuring App Metadata for Linked Roles > Creating an app > Trying it out > Creating the linked role
    > 
    > To try out the app, we'll create a linked role in a server where you have admin permissions. Open up the **Server Settings**, select **Roles**, and click on `Create Role`.
    > 
    > Give the role a name, save it, then click on `Links`. Click the `Add requirement` button, and you should see your bot in the list of available Apps. Click on it, and you will see a setup screen where ...[truncated]
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / Creating an app > Trying it out > Acquiring the role (d=0.2747)
    > Configuring App Metadata for Linked Roles > Creating an app > Trying it out > Acquiring the role
    > 
    > To acquire your newly created role, click the server name in the upper left corner of the screen, and select `Linked Roles`. Click on your role, and it will present the opportunity to connect your account.
    > 
    > When you connect your account, one of the scopes requested in the OAuth flow is `role_connections.write`, which is required for an app to update a user's role connection i ...[truncated]

**Agent trace:**

- tool call: `search_discord_docs` args=`{'query': 'Linked Roles'}`
  - result: "[1] source=tutorials\\configuring-app-metadata-for-linked-roles.mdx | section= | cosine_distance=0.1645\nConfiguring App Metadata for Linked Roles\n\nLinked roles are a type of role in Discord that requires a user to connect to 3rd-party services and meet defined criteria. A role's criteria could just include the user connecting to that service, but it's often more narrow—like having a verified accoun ...[truncated]"

**Final answer:**

**Linked Roles** are a type of role in Discord that require users to connect to a third-party service and meet specific criteria set by an app or server admin. 

Key aspects of linked roles include:
* **Criteria:** Requirements can be as simple as connecting a third-party account, or more specific—such as having a verified account, reaching certain stats, or maintaining a minimum number of followers.
* **App Metadata:** Apps define their own role connection metadata schema (using endpoints like `PUT /users/@me/applications/<application_id>/role-connection`) which server admins can use to configure rules for roles in their servers.
* **OAuth2 Integration:** Apps must set up an OAuth2 flow requesting the `role_connections.write` scope to authenticate users and push updated role connection information to Discord.

Source: [Configuring App Metadata for Linked Roles](tutorials\configuring-app-metadata-for-linked-roles.mdx)

### Turn 2: Give me the .env variables needed for that tutorial, with a comment header containing today's date.

**Vector DB context (top 3 per search query, cosine distance):**

- query: `Configuring App Metadata for Linked Roles .env variables`
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / Creating an app > Registering your metadata schema (d=0.1602)
    > Configuring App Metadata for Linked Roles > Creating an app > Registering your metadata schema
    > 
    > As a one-time step, you must tell Discord which metadata fields you are going to allow admins to use for linked roles associated with your app.
    > 
    > To configure connection metadata for your app, you'll call the PUT /users/@me/applications/&lt;application_id&gt;/role-connection method with application connection role metadata. In the sample app, this is handled in `src/register.js` ...[truncated]
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / (page intro) (d=0.1758)
    > Configuring App Metadata for Linked Roles
    > 
    > Linked roles are a type of role in Discord that requires a user to connect to 3rd-party services and meet defined criteria. A role's criteria could just include the user connecting to that service, but it's often more narrow—like having a verified account, having certain stats, or having more than a certain number of followers.
    > 
    > Apps can define their own role connection metadata, which admins can use to configure linked roles in  ...[truncated]
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / Creating an app > Running your app > Remix the project > Project structure (d=0.1959)
    > Configuring App Metadata for Linked Roles > Creating an app > Running your app > Remix the project > Project structure
    > 
    > All of the files for the project are on the left-hand side. Here's a quick glimpse at the structure:
    > 
    > ```
    > ├── assets     -> images used in this tutorial
    > ├── src
    > ├──├── config.js  -> Parsing of local configuration
    > ├──├── discord.js -> Discord specific auth & API wrapper
    > ├──├── register.js -> Tool to register the metadata sche ...[truncated]
- query: `Configuring App Metadata for Linked Roles DISCORD_CLIENT_ID DISCORD_CLIENT_SECRET`
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / Creating an app > Registering your metadata schema (d=0.1235)
    > Configuring App Metadata for Linked Roles > Creating an app > Registering your metadata schema
    > 
    > As a one-time step, you must tell Discord which metadata fields you are going to allow admins to use for linked roles associated with your app.
    > 
    > To configure connection metadata for your app, you'll call the PUT /users/@me/applications/&lt;application_id&gt;/role-connection method with application connection role metadata. In the sample app, this is handled in `src/register.js` ...[truncated]
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / (page intro) (d=0.1253)
    > Configuring App Metadata for Linked Roles
    > 
    > Linked roles are a type of role in Discord that requires a user to connect to 3rd-party services and meet defined criteria. A role's criteria could just include the user connecting to that service, but it's often more narrow—like having a verified account, having certain stats, or having more than a certain number of followers.
    > 
    > Apps can define their own role connection metadata, which admins can use to configure linked roles in  ...[truncated]
  - `tutorials\configuring-app-metadata-for-linked-roles.mdx` / Creating an app > Running your app > Configure your app (d=0.1564)
    > Configuring App Metadata for Linked Roles > Creating an app > Running your app > Configure your app
    > 
    > There's already some code in your `server.js` file, but you’ll need your app’s token and ID to make requests. All of your credentials can be stored directly in the `.env` file.
    > 
    > It bears repeating that you should never check any credentials or secrets into source control. The getting started project's `.gitignore` comes pre-loaded with `.env` to prevent it.
    > 
    > Fi ...[truncated]

**Agent trace:**

- tool call: `get_time` args=`{'timezone': 'UTC'}`
  - result: 'Thursday, 2026-12-10 12:05:05 UTC (UTC+0000)'
- tool call: `search_discord_docs` args=`{'query': 'Configuring App Metadata for Linked Roles .env variables'}`
  - result: '[1] source=tutorials\\configuring-app-metadata-for-linked-roles.mdx | section=Creating an app > Registering your metadata schema | cosine_distance=0.1602\nConfiguring App Metadata for Linked Roles > Creating an app > Registering your metadata schema\n\nAs a one-time step, you must tell Discord which metadata fields you are going to allow admins to use for linked roles associated with your app.\n\nTo con ...[truncated]'
- tool call: `search_discord_docs` args=`{'query': 'Configuring App Metadata for Linked Roles DISCORD_CLIENT_ID DISCORD_CLIENT_SECRET'}`
  - result: '[1] source=tutorials\\configuring-app-metadata-for-linked-roles.mdx | section=Creating an app > Registering your metadata schema | cosine_distance=0.1235\nConfiguring App Metadata for Linked Roles > Creating an app > Registering your metadata schema\n\nAs a one-time step, you must tell Discord which metadata fields you are going to allow admins to use for linked roles associated with your app.\n\nTo con ...[truncated]'

**Final answer:**

```env
# Date: 2026-12-10

DISCORD_CLIENT_ID: <your OAuth2 client Id>
DISCORD_CLIENT_SECRET: <your OAuth2 client secret>
DISCORD_TOKEN: <your bot token>
DISCORD_REDIRECT_URI: https://<your-project-name>.glitch.me/discord-oauth-callback
COOKIE_SECRET: <random generated UUID>
```

Source: [Configuring App Metadata for Linked Roles](tutorials\configuring-app-metadata-for-linked-roles.mdx)


## No tool

### Turn 1: Hi, what can you help me with?

**Vector DB context (top 3 per search query, cosine distance):**

- (no retrieval performed for this question)

**Agent trace:**

- (no tools called)

**Final answer:**

I can help you build and configure **Discord Activities**, write embedded apps using the **Embedded App SDK**, and work with official Discord developer tutorials. 

Specifically, I can assist with:
* Building and hosting Activities (including Cloudflare Workers setup)
* Using the Embedded App SDK (commands, states, auth, and networking)
* Content Security Policy (CSP), proxies, and gateway connections
* OAuth2 and linked roles for apps
* User-installable apps and community invites

Whenever you have a question or run into an issue while following a Discord guide or tutorial, just let me know!
