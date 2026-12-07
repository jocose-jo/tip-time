import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from views import GameButton, GameView, GameSelect, GameSelectView


class TestGameButton:
    """Test GameButton Discord component."""

    def test_game_button_initialization(self):
        """Test that GameButton initializes with correct attributes."""
        button_id = 100
        run_id = 1234567890
        game_data = {
            "name": "Mario Kart",
            "emoji": "🏎️",
            "status": "PENDING",
            "start": None,
            "end": None
        }
        button = GameButton(button_id, run_id, game_data)

        assert button.label == "🏎️ Mario Kart"
        assert button.run_id == run_id
        assert button.name == "Mario Kart"
        assert button.status == "PENDING"

    def test_game_button_displays_emoji_in_label(self):
        """Test that GameButton includes emoji in label."""
        button_id = 100
        run_id = 1234567890
        game_data = {
            "name": "Valorant",
            "emoji": "🎯",
            "status": "PENDING",
            "start": None,
            "end": None
        }
        button = GameButton(button_id, run_id, game_data)

        assert "🎯" in button.label
        assert "Valorant" in button.label
        assert button.label.startswith("🎯")

    def test_game_button_defaults_emoji_if_missing(self):
        """Test that GameButton defaults to 🎮 if emoji is missing."""
        button_id = 100
        run_id = 1234567890
        game_data = {
            "name": "Unknown Game",
            "status": "PENDING",
            "start": None,
            "end": None
        }
        button = GameButton(button_id, run_id, game_data)

        assert button.label == "🎮 Unknown Game"
        assert "🎮" in button.label

    def test_game_button_custom_id(self):
        """Test that custom_id is properly formatted."""
        button_id = 200
        run_id = 9876543210
        game_data = {
            "name": "Smash Bros",
            "status": "PENDING",
            "start": None,
            "end": None
        }
        button = GameButton(button_id, run_id, game_data)

        # custom_id should include the game name and button_id
        assert "Smash Bros" in button.custom_id
        assert str(button_id) in button.custom_id

    def test_game_button_disabled_when_complete(self):
        """Test that button is disabled when game is complete."""
        button_id = 150
        run_id = 1111111111
        game_data = {
            "name": "Game",
            "status": "COMPLETE",
            "start": None,
            "end": None
        }
        button = GameButton(button_id, run_id, game_data)

        assert button.disabled is True

    def test_game_button_enabled_when_pending(self):
        """Test that button is enabled when game is pending."""
        button_id = 160
        run_id = 2222222222
        game_data = {
            "name": "Game",
            "status": "PENDING",
            "start": None,
            "end": None
        }
        button = GameButton(button_id, run_id, game_data)

        assert button.disabled is False


class TestGameView:
    """Test GameView Discord component."""

    @patch('views.fetch_rdw_run_or_create')
    def test_game_view_initialization(self, mock_fetch):
        """Test that GameView initializes with run data."""
        # Mock the database call
        mock_run_data = {
            "_id": 1234567890,
            "users": ["Alice", "Bob"],
            "status": "IN-PROGRESS",
            "game_data": [
                {"name": "Mario Kart", "status": "PENDING", "start": None, "end": None},
                {"name": "Smash Bros", "status": "PENDING", "start": None, "end": None},
            ]
        }
        mock_fetch.return_value = mock_run_data

        view = GameView(run_id=1234567890, users=[])

        assert view is not None
        # View should have children (buttons) for each game
        assert len(view.children) == 2

    @patch('views.fetch_rdw_run_or_create')
    def test_game_view_contains_all_games(self, mock_fetch):
        """Test that GameView creates buttons for all games."""
        mock_run_data = {
            "_id": 9999999999,
            "users": ["User1"],
            "status": "IN-PROGRESS",
            "game_data": [
                {"name": "Game A", "emoji": "🎮", "status": "PENDING", "start": None, "end": None},
                {"name": "Game B", "emoji": "🎮", "status": "PENDING", "start": None, "end": None},
                {"name": "Game C", "emoji": "🎮", "status": "PENDING", "start": None, "end": None},
            ]
        }
        mock_fetch.return_value = mock_run_data

        view = GameView(run_id=9999999999, users=[])

        labels = [child.label for child in view.children if hasattr(child, 'label')]
        assert len(labels) == 3
        assert any("Game A" in label for label in labels)
        assert any("Game B" in label for label in labels)
        assert any("Game C" in label for label in labels)

    @patch('views.fetch_rdw_run_or_create')
    def test_game_view_captures_emoji_in_buttons(self, mock_fetch):
        """Test that GameView displays emojis in game buttons."""
        mock_run_data = {
            "_id": 1234567890,
            "users": ["Alice"],
            "status": "IN-PROGRESS",
            "game_data": [
                {"name": "Valorant", "emoji": "🎯", "status": "PENDING", "start": None, "end": None},
                {"name": "Mario Kart", "emoji": "🏎️", "status": "PENDING", "start": None, "end": None},
            ]
        }
        mock_fetch.return_value = mock_run_data

        view = GameView(run_id=1234567890, users=[])

        labels = [child.label for child in view.children if hasattr(child, 'label')]
        assert "🎯 Valorant" in labels
        assert "🏎️ Mario Kart" in labels


class TestGameSelect:
    """Test GameSelect dropdown component."""

    @patch('db.rdw_game_collection')
    def test_game_select_initialization(self, mock_collection):
        """Test that GameSelect initializes with games and emojis."""
        mock_collection.find.return_value = [
            {"name": "Valorant", "emoji": "🎯"},
            {"name": "Mario Kart", "emoji": "🏎️"},
            {"name": "Smash Bros", "emoji": "🥊"},
        ]

        game_select = GameSelect(initiator_id=123456789)

        assert game_select.placeholder == "Select games (1-10)"
        assert len(game_select.options) == 3
        assert game_select.min_values == 1
        assert game_select.max_values == 3

    @patch('db.rdw_game_collection')
    def test_game_select_displays_emojis(self, mock_collection):
        """Test that GameSelect options include emojis."""
        games = [
            {"name": "Valorant", "emoji": "🎯"},
            {"name": "Mario Kart", "emoji": "🏎️"},
        ]
        mock_collection.find.return_value = games

        game_select = GameSelect(initiator_id=123456789)

        options = game_select.options
        # Emojis are converted to PartialEmoji objects by discord.py
        emoji_strings = [str(opt.emoji) for opt in options]
        assert any("🎯" in str(emoji) for emoji in emoji_strings)
        assert any("🏎️" in str(emoji) for emoji in emoji_strings)

    @patch('db.rdw_game_collection')
    def test_game_select_defaults_emoji_if_missing(self, mock_collection):
        """Test that GameSelect defaults to 🎮 if emoji is missing."""
        games = [
            {"name": "Unknown Game"},
            {"name": "Valorant", "emoji": "🎯"},
        ]
        mock_collection.find.return_value = games

        game_select = GameSelect(initiator_id=123456789)

        options = game_select.options
        emoji_strings = [str(opt.emoji) for opt in options]
        # Should have default emoji for first game
        assert any("🎮" in str(emoji) for emoji in emoji_strings)
        assert any("🎯" in str(emoji) for emoji in emoji_strings)

    @patch('db.rdw_game_collection')
    def test_game_select_caps_at_25_games(self, mock_collection):
        """Test that GameSelect respects Discord's 25-option limit."""
        # Create 30 games
        games = [{"name": f"Game {i}", "emoji": "🎮"} for i in range(30)]
        mock_collection.find.return_value = games

        game_select = GameSelect(initiator_id=123456789)

        # Only first 25 should be included
        assert len(game_select.options) <= 25


class TestGameSelectView:
    """Test GameSelectView Discord component."""

    @patch('db.rdw_game_collection')
    def test_game_select_view_initialization(self, mock_collection):
        """Test that GameSelectView initializes with GameSelect."""
        mock_collection.find.return_value = [
            {"name": "Valorant", "emoji": "🎯"},
        ]

        mock_guild = MagicMock()
        view = GameSelectView(initiator_id=123456789, guild=mock_guild)

        assert view.selected_games == []
        assert view.initiator_id == 123456789
        assert view.guild == mock_guild
        # Should have GameSelect plus Continue and Cancel buttons
        assert len(view.children) == 3

    @patch('db.rdw_game_collection')
    async def test_game_select_view_continue_button_enabled(self, mock_collection):
        """Test that Continue button exists in GameSelectView."""
        mock_collection.find.return_value = [{"name": "Game", "emoji": "🎮"}]
        mock_guild = MagicMock()

        view = GameSelectView(initiator_id=123456789, guild=mock_guild)

        # Check that Continue button exists
        buttons = [child for child in view.children if hasattr(child, 'label')]
        labels = [btn.label for btn in buttons]
        assert "Continue" in labels

    @patch('db.rdw_game_collection')
    async def test_game_select_view_cancel_button_enabled(self, mock_collection):
        """Test that Cancel button exists in GameSelectView."""
        mock_collection.find.return_value = [{"name": "Game", "emoji": "🎮"}]
        mock_guild = MagicMock()

        view = GameSelectView(initiator_id=123456789, guild=mock_guild)

        # Check that Cancel button exists
        buttons = [child for child in view.children if hasattr(child, 'label')]
        labels = [btn.label for btn in buttons]
        assert "Cancel" in labels
