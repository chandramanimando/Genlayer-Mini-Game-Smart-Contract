#v0.1.0
# { "Depends": "py-genlayer:latest" }

from genlayer import *

class MysteryBoxAdventure(gl.Contract):
    # Game state
    game_name: str
    total_boxes_opened: u256
    total_players: u256
    
    # Player data (stored as serialized strings)
    player_inventories: str  # Format: "player1:item1,item2|player2:item3,item4|"
    player_scores: str       # Format: "player1:100|player2:250|"
    player_levels: str       # Format: "player1:3|player2:5|"
    
    # Box types available
    box_types: str           # Common, Rare, Epic, Legendary
    
    # Game statistics
    rarest_item_found: str
    highest_score: u256
    champion_player: str
    
    # Quest system
    active_quests: str       # Format: "player1:quest_description|player2:quest_desc|"
    
    def __init__(self, name: str):
        self.game_name = name
        self.total_boxes_opened = 0
        self.total_players = 0
        self.player_inventories = ""
        self.player_scores = ""
        self.player_levels = ""
        self.box_types = "Common,Rare,Epic,Legendary"
        self.rarest_item_found = "None"
        self.highest_score = 0
        self.champion_player = "None"
        self.active_quests = ""
    
    # ===== CORE GAME FUNCTIONS =====
    
    @gl.public.write
    def register_player(self, player_name: str) -> str:
        """Register a new player in the game"""
        # Check if player already exists
        if player_name in self.player_scores:
            return f"Player {player_name} already registered!"
        
        # Initialize player data
        self.player_inventories += f"{player_name}:|"
        self.player_scores += f"{player_name}:0|"
        self.player_levels += f"{player_name}:1|"
        self.total_players += 1
        
        return f"Welcome {player_name}! You are player #{self.total_players}. Ready to explore mystery boxes!"
    
    @gl.public.write
    async def open_mystery_box(self, player_name: str, box_type: str) -> str:
        """Open a mystery box and get AI-generated content"""
        # Verify player exists
        if player_name not in self.player_scores:
            return "Error: Player not registered! Use register_player first."
        
        # Get player's current inventory and level
        player_inventory = self._get_player_data(player_name, self.player_inventories)
        player_level = self._get_player_data(player_name, self.player_levels)
        
        # AI generates box contents
        prompt = f"""
        You are the Game Master for Mystery Box Adventure.
        
        Player: {player_name}
        Player Level: {player_level}
        Current Inventory: {player_inventory}
        Box Type: {box_type}
        
        Generate contents for this mystery box. Include:
        1. Item name (creative and unique)
        2. Item rarity (common/rare/epic/legendary)
        3. Points value (10-100 based on rarity)
        4. Special effect or power (optional)
        5. A short flavor text (one sentence)
        
        Make it exciting and match the box type!
        
        Format: item_name|rarity|points|effect|flavor_text
        
        Example: Glowing Crystal Sword|epic|75|+50% attack power|A blade that hums with ancient energy
        """
        
        ai_response = await gl.exec_llm_call(prompt)
        
        # Parse AI response
        parts = ai_response.strip().split("|")
        if len(parts) >= 5:
            item_name = parts[0]
            rarity = parts[1]
            points = parts[2]
            effect = parts[3]
            flavor = parts[4]
            
            # Update player inventory
            self._add_to_inventory(player_name, item_name)
            
            # Update player score
            try:
                points_value = int(points)
                self._add_points(player_name, points_value)
            except:
                points_value = 10
                self._add_points(player_name, 10)
            
            # Update game stats
            self.total_boxes_opened += 1
            
            # Check for new rarest item
            if rarity.lower() == "legendary":
                self.rarest_item_found = item_name
            
            return f"""
🎁 BOX OPENED! 🎁

Item: {item_name}
Rarity: {rarity.upper()}
Points: +{points}
Effect: {effect}
Description: {flavor}

Your total score: {self._get_player_data(player_name, self.player_scores)}
            """
        
        return "Error: Could not generate box contents. Try again!"
    
    @gl.public.write
    async def request_quest(self, player_name: str) -> str:
        """Get an AI-generated quest based on player's current state"""
        if player_name not in self.player_scores:
            return "Error: Player not registered!"
        
        player_inventory = self._get_player_data(player_name, self.player_inventories)
        player_score = self._get_player_data(player_name, self.player_scores)
        player_level = self._get_player_data(player_name, self.player_levels)
        
        prompt = f"""
        Generate a quest for a player in Mystery Box Adventure.
        
        Player: {player_name}
        Level: {player_level}
        Score: {player_score}
        Inventory: {player_inventory}
        
        Create a quest that:
        1. Matches their level
        2. Uses items they might have
        3. Has a clear objective
        4. Offers a reward
        
        Format: quest_title|objective|reward|difficulty
        
        Example: The Shadow Collector|Collect 3 rare shadow items|500 points + Epic Mystery Box|Medium
        
        Be creative and exciting!
        """
        
        quest = await gl.exec_llm_call(prompt)
        
        # Store quest for player
        self.active_quests += f"{player_name}:{quest}|"
        
        parts = quest.split("|")
        if len(parts) >= 4:
            return f"""
🗺️ NEW QUEST AVAILABLE! 🗺️

Title: {parts[0]}
Objective: {parts[1]}
Reward: {parts[2]}
Difficulty: {parts[3]}

Good luck, {player_name}!
            """
        
        return f"Quest generated: {quest}"
    
    @gl.public.write
    async def complete_quest(self, player_name: str) -> str:
        """AI evaluates if player can complete their active quest"""
        if player_name not in self.active_quests:
            return "No active quest! Use request_quest first."
        
        player_inventory = self._get_player_data(player_name, self.player_inventories)
        player_quest = self._get_player_data(player_name, self.active_quests)
        
        prompt = f"""
        Evaluate if this player can complete their quest.
        
        Player: {player_name}
        Quest: {player_quest}
        Inventory: {player_inventory}
        
        Can they complete it based on their inventory?
        
        Respond: SUCCESS|reward_amount or FAILED|reason
        
        Be fair but strict!
        """
        
        result = await gl.exec_llm_call(prompt)
        
        if "SUCCESS" in result:
            parts = result.split("|")
            if len(parts) >= 2:
                try:
                    reward = int(parts[1])
                    self._add_points(player_name, reward)
                    self._level_up_check(player_name)
                    
                    # Remove completed quest
                    self.active_quests = self.active_quests.replace(f"{player_name}:{player_quest}|", "")
                    
                    return f"""
✅ QUEST COMPLETED! ✅

{result}

Points earned: {reward}
New total: {self._get_player_data(player_name, self.player_scores)}
                    """
                except:
                    pass
        
        return f"❌ Quest Failed: {result}"
    
    @gl.public.write
    def trade_item(self, from_player: str, to_player: str, item_name: str) -> str:
        """Trade an item between players"""
        # Check both players exist
        if from_player not in self.player_scores or to_player not in self.player_scores:
            return "Error: One or both players not found!"
        
        # Check if from_player has the item
        from_inventory = self._get_player_data(from_player, self.player_inventories)
        
        if item_name not in from_inventory:
            return f"{from_player} doesn't have {item_name}!"
        
        # Remove from sender
        self._remove_from_inventory(from_player, item_name)
        
        # Add to receiver
        self._add_to_inventory(to_player, item_name)
        
        return f"✅ Trade complete! {from_player} sent {item_name} to {to_player}"
    
    @gl.public.write
    async def battle_ai_boss(self, player_name: str) -> str:
        """Challenge an AI-generated boss battle"""
        if player_name not in self.player_scores:
            return "Error: Player not registered!"
        
        player_inventory = self._get_player_data(player_name, self.player_inventories)
        player_level = self._get_player_data(player_name, self.player_levels)
        player_score = self._get_player_data(player_name, self.player_scores)
        
        prompt = f"""
        Create an epic boss battle scenario!
        
        Player: {player_name}
        Level: {player_level}
        Score: {player_score}
        Inventory: {player_inventory}
        
        Generate:
        1. Boss name and description
        2. Battle outcome (WIN/LOSE) based on player's level and items
        3. Reward if WIN (points)
        4. Dramatic battle description (2-3 sentences)
        
        Format: boss_name|outcome|reward|description
        
        Make it epic and fair!
        """
        
        battle = await gl.exec_llm_call(prompt)
        parts = battle.split("|")
        
        if len(parts) >= 4:
            boss_name = parts[0]
            outcome = parts[1]
            reward = parts[2]
            description = parts[3]
            
            if "WIN" in outcome.upper():
                try:
                    reward_points = int(reward)
                    self._add_points(player_name, reward_points)
                    self._level_up_check(player_name)
                    
                    return f"""
⚔️ BOSS BATTLE! ⚔️

Boss: {boss_name}

{description}

RESULT: VICTORY! 🏆
Reward: {reward} points!

New Score: {self._get_player_data(player_name, self.player_scores)}
                    """
                except:
                    pass
            else:
                return f"""
⚔️ BOSS BATTLE! ⚔️

Boss: {boss_name}

{description}

RESULT: DEFEAT! 💀
Train harder and try again!
                """
        
        return f"Battle result: {battle}"
    
    # ===== VIEW FUNCTIONS =====
    
    @gl.public.view
    def get_player_stats(self, player_name: str) -> str:
        """Get complete stats for a player"""
        if player_name not in self.player_scores:
            return "Player not found!"
        
        inventory = self._get_player_data(player_name, self.player_inventories)
        score = self._get_player_data(player_name, self.player_scores)
        level = self._get_player_data(player_name, self.player_levels)
        
        # Count items
        item_count = len(inventory.split(",")) if inventory else 0
        
        return f"""
👤 PLAYER STATS: {player_name}

Level: {level}
Score: {score} points
Items: {item_count}
Inventory: {inventory if inventory else "Empty"}

Game Rank: #{self._get_player_rank(player_name)}
        """
    
    @gl.public.view
    def get_leaderboard(self) -> str:
        """Show top 5 players"""
        if not self.player_scores:
            return "No players yet!"
        
        # Parse all player scores
        players = []
        entries = self.player_scores.split("|")
        
        for entry in entries:
            if ":" in entry:
                parts = entry.split(":")
                if len(parts) >= 2:
                    name = parts[0]
                    try:
                        score = int(parts[1])
                        players.append((name, score))
                    except:
                        pass
        
        # Sort by score
        players.sort(key=lambda x: x[1], reverse=True)
        
        # Build leaderboard
        leaderboard = "🏆 LEADERBOARD 🏆\n\n"
        for i, (name, score) in enumerate(players[:5], 1):
            leaderboard += f"{i}. {name}: {score} points\n"
        
        return leaderboard
    
    @gl.public.view
    def get_game_stats(self) -> str:
        """Get overall game statistics"""
        return f"""
📊 GAME STATISTICS

Game: {self.game_name}
Total Players: {self.total_players}
Boxes Opened: {self.total_boxes_opened}
Rarest Item: {self.rarest_item_found}
Champion: {self.champion_player}
High Score: {self.highest_score}

Box Types: {self.box_types}
        """
    
    @gl.public.view
    async def get_game_tips(self) -> str:
        """AI generates helpful tips for players"""
        prompt = f"""
        Generate 3 helpful tips for playing Mystery Box Adventure.
        
        Current game stats:
        - Total players: {self.total_players}
        - Boxes opened: {self.total_boxes_opened}
        - Rarest item: {self.rarest_item_found}
        
        Tips should be:
        1. Actionable
        2. Strategic
        3. Encouraging
        
        Format: tip1|tip2|tip3
        
        Keep each tip to one sentence.
        """
        
        tips = await gl.exec_llm_call(prompt)
        parts = tips.split("|")
        
        result = "💡 GAME TIPS 💡\n\n"
        for i, tip in enumerate(parts[:3], 1):
            result += f"{i}. {tip.strip()}\n"
        
        return result
    
    # ===== HELPER FUNCTIONS =====
    
    def _get_player_data(self, player_name: str, data_string: str) -> str:
        """Extract player data from a formatted string"""
        entries = data_string.split("|")
        for entry in entries:
            if f"{player_name}:" in entry:
                parts = entry.split(":")
                if len(parts) >= 2:
                    return parts[1]
        return ""
    
    def _add_to_inventory(self, player_name: str, item: str) -> None:
        """Add an item to player's inventory"""
        entries = self.player_inventories.split("|")
        new_inventories = ""
        
        for entry in entries:
            if f"{player_name}:" in entry:
                parts = entry.split(":")
                if len(parts) >= 2:
                    current_items = parts[1]
                    if current_items:
                        new_inventories += f"{player_name}:{current_items},{item}|"
                    else:
                        new_inventories += f"{player_name}:{item}|"
                else:
                    new_inventories += f"{player_name}:{item}|"
            elif entry:
                new_inventories += f"{entry}|"
        
        self.player_inventories = new_inventories
    
    def _remove_from_inventory(self, player_name: str, item: str) -> None:
        """Remove an item from player's inventory"""
        entries = self.player_inventories.split("|")
        new_inventories = ""
        
        for entry in entries:
            if f"{player_name}:" in entry:
                parts = entry.split(":")
                if len(parts) >= 2:
                    items = parts[1].split(",")
                    # Remove first occurrence of item
                    if item in items:
                        items.remove(item)
                    new_items = ",".join(items)
                    new_inventories += f"{player_name}:{new_items}|"
            elif entry:
                new_inventories += f"{entry}|"
        
        self.player_inventories = new_inventories
    
    def _add_points(self, player_name: str, points: u256) -> None:
        """Add points to a player's score"""
        entries = self.player_scores.split("|")
        new_scores = ""
        
        for entry in entries:
            if f"{player_name}:" in entry:
                parts = entry.split(":")
                if len(parts) >= 2:
                    try:
                        current_score = int(parts[1])
                        new_score = current_score + points
                        new_scores += f"{player_name}:{new_score}|"
                        
                        # Update highest score
                        if new_score > self.highest_score:
                            self.highest_score = new_score
                            self.champion_player = player_name
                    except:
                        new_scores += f"{player_name}:{points}|"
            elif entry:
                new_scores += f"{entry}|"
        
        self.player_scores = new_scores
    
    def _level_up_check(self, player_name: str) -> None:
        """Check if player should level up (every 100 points)"""
        score_str = self._get_player_data(player_name, self.player_scores)
        try:
            score = int(score_str)
            new_level = (score // 100) + 1
            
            # Update level
            entries = self.player_levels.split("|")
            new_levels = ""
            
            for entry in entries:
                if f"{player_name}:" in entry:
                    new_levels += f"{player_name}:{new_level}|"
                elif entry:
                    new_levels += f"{entry}|"
            
            self.player_levels = new_levels
        except:
            pass
    
    def _get_player_rank(self, player_name: str) -> u256:
        """Get player's rank on leaderboard"""
        players = []
        entries = self.player_scores.split("|")
        
        for entry in entries:
            if ":" in entry:
                parts = entry.split(":")
                if len(parts) >= 2:
                    name = parts[0]
                    try:
                        score = int(parts[1])
                        players.append((name, score))
                    except:
                        pass
        
        players.sort(key=lambda x: x[1], reverse=True)
        
        for i, (name, score) in enumerate(players, 1):
            if name == player_name:
                return i
        
        return 0