"""
Prompt Builder Service
Combines character appearance with user prompts for consistent character generation.
"""
from typing import Optional
from dataclasses import dataclass


@dataclass
class CharacterData:
    name: str
    appearance: str
    style_preset: dict
    negative_prompt: str


class PromptBuilder:
    """
    Builds final prompts by combining character appearance with user's action prompt.
    Ensures consistent character across all generations.
    """
    
    # Quality suffixes
    QUALITY_SUFFIX = "highly detailed, professional photography, 8k, sharp focus"
    
    # Default negative prompt
    DEFAULT_NEGATIVE = "blurry, low quality, distorted, ugly, deformed, bad anatomy, watermark, text, logo"
    
    def build_prompt(
        self, 
        user_prompt: str, 
        character: Optional[CharacterData] = None
    ) -> str:
        """
        Build final prompt for generation.
        
        Args:
            user_prompt: What user wants (action, scene, etc.)
            character: Character data with appearance and style
            
        Returns:
            Combined prompt: character appearance + user prompt + quality suffix
            
        Example:
            character.appearance = "beautiful woman with long red hair, blue eyes, fit body"
            user_prompt = "dancing at a party, wearing elegant dress"
            
            Result: "beautiful woman with long red hair, blue eyes, fit body, 
                     dancing at a party, wearing elegant dress,
                     highly detailed, professional photography, 8k, sharp focus"
        """
        parts = []
        
        # 1. Character appearance (if provided)
        if character and character.appearance:
            parts.append(character.appearance.strip())
        
        # 2. User's prompt
        if user_prompt:
            parts.append(user_prompt.strip())
        
        # 3. Style preset suffix (if any)
        if character and character.style_preset:
            style_suffix = character.style_preset.get("suffix", "")
            if style_suffix:
                parts.append(style_suffix)
        
        # 4. Quality suffix
        parts.append(self.QUALITY_SUFFIX)
        
        return ", ".join(filter(None, parts))
    
    def build_negative_prompt(self, character: Optional[CharacterData] = None) -> str:
        """
        Build negative prompt combining defaults with character-specific negatives.
        """
        negatives = [self.DEFAULT_NEGATIVE]
        
        if character and character.negative_prompt:
            negatives.append(character.negative_prompt.strip())
        
        return ", ".join(negatives)
    
    def from_db_model(self, character) -> CharacterData:
        """Convert database Character model to CharacterData."""
        return CharacterData(
            name=character.name,
            appearance=character.appearance,
            style_preset=character.style_preset or {},
            negative_prompt=character.negative_prompt or ""
        )


# Singleton instance
prompt_builder = PromptBuilder()
