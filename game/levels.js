window.LEVELS = {
  "version": 1,
  "grid": {
    "cols": 46,
    "rows": 25,
    "tile": 20
  },
  "fairness": {
    "minEnemyDistance": 7,
    "maxHitFraction": 0.4,
    "trapMinDistance": 3,
    "guaranteedMendFloor": 1,
    "maxGenAttempts": 80
  },
  "enemyCost": {
    "Grave Rat": 1,
    "Warded Wisp": 2,
    "Mana Leech": 2,
    "Gargoyle Sentry": 3
  },
  "potionWeights": {
    "Mend Wounds": 3,
    "Mana Surge": 3,
    "Stoneskin": 2,
    "Confusion": 2
  },
  "scrollWeights": {
    "Clairvoyance": 3,
    "Haste": 2,
    "Thunderclap": 2,
    "Rust": 2
  },
  "floors": [
    {
      "floor": 1,
      "name": "Flooded Cellars",
      "exit": "stairs",
      "rooms": {
        "min": 6,
        "max": 8,
        "minW": 4,
        "maxW": 9,
        "minH": 3,
        "maxH": 6,
        "placeTries": 400
      },
      "extraCorridors": 1,
      "enemyBudget": 4,
      "enemyHpBonus": 0,
      "enemyDmgBonus": 0,
      "enemies": [
        {
          "type": "Grave Rat",
          "weight": 1
        }
      ],
      "guaranteedEnemies": [],
      "boss": null,
      "itemCount": 4,
      "items": [
        {
          "name": "Murky Potion",
          "weight": 3
        },
        {
          "name": "Unmarked Scroll",
          "weight": 2
        }
      ],
      "guaranteedItems": [
        "Potion of Mend Wounds",
        "Oil Flask",
        "Oil Flask"
      ],
      "weaponCount": 0,
      "weapons": [],
      "traps": 0,
      "theme": {
        "wall": "#4a5f6b",
        "wallHi": "#6a8794",
        "floor": "#26363e",
        "floorHi": "#31454f",
        "deco": "#3c7a9a"
      }
    },
    {
      "floor": 2,
      "name": "Ossuary",
      "exit": "stairs",
      "rooms": {
        "min": 6,
        "max": 9,
        "minW": 4,
        "maxW": 9,
        "minH": 3,
        "maxH": 6,
        "placeTries": 400
      },
      "extraCorridors": 2,
      "enemyBudget": 10,
      "enemyHpBonus": 0,
      "enemyDmgBonus": 0,
      "enemies": [
        {
          "type": "Grave Rat",
          "weight": 2
        },
        {
          "type": "Warded Wisp",
          "weight": 2
        }
      ],
      "guaranteedEnemies": [
        "Warded Wisp"
      ],
      "boss": null,
      "itemCount": 4,
      "items": [
        {
          "name": "Murky Potion",
          "weight": 3
        },
        {
          "name": "Unmarked Scroll",
          "weight": 3
        }
      ],
      "guaranteedItems": [
        "Tome of Frost Ward",
        "Oil Flask",
        "Oil Flask"
      ],
      "weaponCount": 1,
      "weapons": [
        {
          "name": "Longsword",
          "weight": 1
        },
        {
          "name": "Warhammer",
          "weight": 1
        }
      ],
      "traps": 0,
      "theme": {
        "wall": "#5f5a4e",
        "wallHi": "#857d6a",
        "floor": "#302d27",
        "floorHi": "#3d3931",
        "deco": "#c9c0a4"
      }
    },
    {
      "floor": 3,
      "name": "Sunken Chapel",
      "exit": "stairs",
      "rooms": {
        "min": 7,
        "max": 9,
        "minW": 4,
        "maxW": 9,
        "minH": 3,
        "maxH": 6,
        "placeTries": 400
      },
      "extraCorridors": 2,
      "enemyBudget": 12,
      "enemyHpBonus": 1,
      "enemyDmgBonus": 0,
      "enemies": [
        {
          "type": "Grave Rat",
          "weight": 1
        },
        {
          "type": "Warded Wisp",
          "weight": 2
        },
        {
          "type": "Mana Leech",
          "weight": 3
        }
      ],
      "guaranteedEnemies": [
        "Mana Leech"
      ],
      "boss": null,
      "itemCount": 4,
      "items": [
        {
          "name": "Murky Potion",
          "weight": 3
        },
        {
          "name": "Unmarked Scroll",
          "weight": 2
        }
      ],
      "guaranteedItems": [
        "Tome of Mending Light",
        "Oil Flask",
        "Oil Flask"
      ],
      "weaponCount": 1,
      "weapons": [
        {
          "name": "Warhammer",
          "weight": 1
        },
        {
          "name": "Rapier",
          "weight": 1
        }
      ],
      "traps": 2,
      "theme": {
        "wall": "#4a4e70",
        "wallHi": "#6a70a0",
        "floor": "#25273c",
        "floorHi": "#30334c",
        "deco": "#7b6fc0"
      }
    },
    {
      "floor": 4,
      "name": "Ember Forge",
      "exit": "stairs",
      "rooms": {
        "min": 7,
        "max": 10,
        "minW": 4,
        "maxW": 10,
        "minH": 3,
        "maxH": 6,
        "placeTries": 400
      },
      "extraCorridors": 2,
      "enemyBudget": 15,
      "enemyHpBonus": 1,
      "enemyDmgBonus": 1,
      "enemies": [
        {
          "type": "Grave Rat",
          "weight": 1
        },
        {
          "type": "Warded Wisp",
          "weight": 1
        },
        {
          "type": "Mana Leech",
          "weight": 2
        },
        {
          "type": "Gargoyle Sentry",
          "weight": 2
        }
      ],
      "guaranteedEnemies": [
        "Gargoyle Sentry"
      ],
      "boss": null,
      "itemCount": 4,
      "items": [
        {
          "name": "Murky Potion",
          "weight": 3
        },
        {
          "name": "Unmarked Scroll",
          "weight": 2
        }
      ],
      "guaranteedItems": [
        "Oil Flask"
      ],
      "weaponCount": 1,
      "weapons": [
        {
          "name": "Longsword",
          "weight": 1
        },
        {
          "name": "Rapier",
          "weight": 1
        },
        {
          "name": "Bloodthorn Blade",
          "weight": 2
        }
      ],
      "traps": 6,
      "theme": {
        "wall": "#66392f",
        "wallHi": "#925444",
        "floor": "#301d18",
        "floorHi": "#3e261f",
        "deco": "#e8782f"
      }
    },
    {
      "floor": 5,
      "name": "Heart Sanctum",
      "exit": "core",
      "rooms": {
        "min": 6,
        "max": 8,
        "minW": 5,
        "maxW": 10,
        "minH": 4,
        "maxH": 7,
        "placeTries": 500
      },
      "extraCorridors": 2,
      "enemyBudget": 12,
      "enemyHpBonus": 2,
      "enemyDmgBonus": 1,
      "enemies": [
        {
          "type": "Warded Wisp",
          "weight": 1
        },
        {
          "type": "Mana Leech",
          "weight": 1
        },
        {
          "type": "Gargoyle Sentry",
          "weight": 1
        }
      ],
      "guaranteedEnemies": [],
      "boss": "Heart Warden",
      "itemCount": 3,
      "items": [
        {
          "name": "Murky Potion",
          "weight": 3
        },
        {
          "name": "Unmarked Scroll",
          "weight": 2
        }
      ],
      "guaranteedItems": [
        "Oil Flask"
      ],
      "weaponCount": 0,
      "weapons": [],
      "traps": 4,
      "theme": {
        "wall": "#5c2532",
        "wallHi": "#88394a",
        "floor": "#2c131a",
        "floorHi": "#3a1b23",
        "deco": "#e0384f"
      }
    }
  ]
};
