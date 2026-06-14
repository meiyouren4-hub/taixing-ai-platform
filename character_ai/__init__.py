"""Taixing Character AI — CharacterBrain, Memory, Chat.

Architecture:
  1. Profile — identity, faction, power level
  2. Personality — traits, speaking style, values
  3. Memories — short-term + long-term memory system
  4. Goals — derived from events + memories + faction
  5. Relationships — graph-based affinity system
  6. CurrentState — status, energy, location, tick

Usage:
    from character_ai import build_brain, chat_character
    brain = build_brain("Lu Yin")
    reply = chat_character("Lu Yin", "Who are you?")
"""
