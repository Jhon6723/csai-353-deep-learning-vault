# Albion Online — Economy and Market Guide

## Currency Overview

- **Silver**: The primary in-game currency. Used for everything: buying gear, food, mounts, crafting materials.
- **Gold**: Premium currency. Bought with real money OR purchased from other players using Silver.
  - Gold is mainly used for Premium Status, which doubles your Fame gains and crafting yield.
  - **Important**: Gold cannot directly buy power — it only affects progression speed.

## How Markets Work

Albion Online has **local markets** — each city has its own market with different prices.
There is no global auction house. This creates trading opportunities between cities.

Key market cities and their specialties:
- **Caerleon**: Central location, highest traffic, good for most items. Black Market is here.
- **Bridgewatch**: Eastern city, strong in cloth (Steppe resources nearby).
- **Fort Sterling**: Northern city, strong in metal (Highland ore nearby).
- **Lymhurst**: Western city, strong in leather (Forest hides nearby).
- **Martlock**: Northwestern city, strong in wood (Farmland nearby).
- **Thetford**: Southern city, strong in stone and fiber.

## The Black Market

The Black Market (located in Caerleon) is a unique mechanic:
- Non-player-controlled monsters drop items sourced from the Black Market.
- The Black Market buys crafted items from players to "supply" monster loot.
- When a monster loot table needs an item, a buy order appears on the Black Market.
- **Strategy**: Craft items in bulk and sell them to the Black Market for guaranteed profit,
  especially during server maintenance windows when loot tables reset.

## Refining Bonuses

Each Royal City has a **15% refining bonus** for one specific resource type:

| City           | Refining Bonus |
|----------------|----------------|
| Bridgewatch    | Cloth (Fiber)  |
| Fort Sterling  | Metal (Ore)    |
| Lymhurst       | Leather (Hide) |
| Martlock       | Wood           |
| Thetford       | Stone (Rock)   |
| Caerleon       | None           |

**How to use this**: Always refine your resources in the city with the matching bonus
to get 15% more refined materials, reducing your production cost.

## Silver Farming Strategies

### Best Methods for New Players (T4–T5)
1. **Solo Dungeons (Randomized)**: Fast silver, especially in yellow zones. 50k–200k silver/hour at T4.
2. **Gathering**: Consistent income. T4 resources in blue/yellow zones are safe.
3. **Crafting + Selling**: Buy raw materials, craft gear, sell on market. Profit from refining bonuses.
4. **Fishing**: Relaxed activity, good silver for AFK-style play.

### Advanced Methods (T5+)
- **Corrupted Dungeons**: High risk, high reward. Can earn 500k–2M silver/hour.
- **HCE (Hardcore Expeditions)**: Best silver per hour in PvE, but requires a good group.
- **Transport Trading**: Buy cheap in one city, sell expensive in another. Requires capital.
- **Island Farming**: Set up farms/farms on your personal island for passive income.

## Understanding Buy and Sell Orders

- **Sell Order**: List your item at a price; buyers come to you. Takes 3% tax.
- **Buy Order**: Set a price you are willing to pay; sellers fill your order.
- **Instant Buy/Sell**: Fill existing orders immediately (pays a premium).

**Tip for beginners**: Always check the price history before listing. Undercutting by 1 silver
is a common strategy to get your item sold faster.

## Albion Online Data API

Live market prices are available via the community-maintained API:
- Endpoint: `https://www.albion-online-data.com/api/v2/stats/prices/{ITEM_ID}`
- Example: `https://www.albion-online-data.com/api/v2/stats/prices/T4_SWORD?locations=Caerleon`
- Data includes: sell_price_min, sell_price_max, buy_price_min, buy_price_max per city.
- Updated by players running the Albion Online Data Client (community project).
