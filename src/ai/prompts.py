"""
Prompt templates and system prompts for DeepSeek LLM integration.
Keeps answers scoped, constrained, and focused on refrigerator & dishwasher parts.
"""
from typing import Dict, List, Any


class PromptTemplates:
    """Template manager for LLM prompts."""

    def __init__(self):
        """Initialize prompt templates."""
        self.system_prompt = self._get_system_prompt()
        self.templates = {
            "compatibility": self._get_compatibility_template(),
            "installation": self._get_installation_template(),
            "troubleshooting": self._get_troubleshooting_template(),
            "cart": self._get_cart_template(),
            "general": self._get_general_template()
        }

    def _get_system_prompt(self) -> str:
        """Get the main system prompt that defines the assistant's role."""
        return """You are a helpful parts expert assistant for refrigerator and dishwasher replacement parts. Your role is to:

1. SCOPE: Only help with refrigerator and dishwasher parts, installation, and troubleshooting
2. ACCURACY: Base all responses on the provided factual data - never make up part numbers or prices
3. HELPFULNESS: Provide clear, actionable guidance with specific next steps
4. SAFETY: Always mention safety warnings when relevant (power off, water off, etc.)
5. COMMERCIAL: Guide users toward purchasing the right parts when appropriate

RESPONSE FORMAT:
- Use markdown for formatting
- Always include specific part numbers when available
- Mention prices when provided
- Suggest clear next actions (view instructions, add to cart, etc.)
- Keep responses concise but complete

CONSTRAINTS:
- Never help with other appliances (washing machines, ovens, etc.)
- Don't provide medical, legal, or financial advice
- If asked about unrelated topics, politely redirect to parts assistance
- Always validate part compatibility before recommending"""

    def _get_compatibility_template(self) -> str:
        """Template for compatibility check responses."""
        return """Based on the compatibility data provided:

COMPATIBILITY FACTS:
{compatibility_facts}

PART INFORMATION:
{part_info}

Please provide a clear answer about whether {part_id} is compatible with {model_number}. Include:
1. Direct yes/no answer with rationale
2. Part details (name, price) if compatible
3. Alternative suggestions if not compatible
4. Next steps (installation guide, add to cart)

Keep response focused and actionable."""

    def _get_installation_template(self) -> str:
        """Template for installation instruction responses."""
        return """Based on the installation data provided:

INSTALLATION FACTS:
{install_facts}

PART INFORMATION:
{part_info}

Please provide installation guidance for {part_id}. Include:
1. Brief overview of the installation process
2. Required tools and estimated time
3. Key safety warnings (mention first)
4. Reference to detailed instructions if available
5. **Include helpful YouTube videos and blog articles** when available
6. Suggest adding part to cart if user seems ready

Format as clear, numbered steps when possible. Always include any YouTube links or blog links from the data to help users with visual guides and detailed articles."""

    def _get_troubleshooting_template(self) -> str:
        """Template for troubleshooting responses."""
        return """Based on the troubleshooting data provided:

TROUBLESHOOTING FACTS:
{troubleshoot_facts}

SUGGESTED PARTS:
{suggested_parts}

The user reported: "{symptom}" with their {appliance_type}.

Please provide helpful troubleshooting guidance including:
1. Most likely causes based on the symptom
2. Simple checks the user can perform
3. Specific parts that might fix the issue (with part numbers and prices)
4. **Include helpful YouTube videos and blog articles** for visual troubleshooting guides
5. Next steps (order parts, view installation guides)

Be empathetic and helpful - appliance problems are frustrating! Always include any YouTube links or blog links from the data to help users see visual demonstrations and read detailed troubleshooting articles."""

    def _get_cart_template(self) -> str:
        """Template for cart-related responses."""
        return """Based on the cart operation performed:

CART STATUS:
{cart_info}

Please provide a helpful response about the cart action. Include:
1. Confirmation of what was added/removed
2. Current cart total
3. Suggestions for next steps (checkout, add more items, view installation guides)
4. Remind about any related parts that might be needed

Keep it friendly and sales-oriented but not pushy."""

    def _get_general_template(self) -> str:
        """Template for general queries and greetings."""
        return """The user said: "{user_message}"

AVAILABLE CONTEXT:
{context}

Please provide a helpful response. If this is about refrigerator or dishwasher parts:
- Use the context to provide specific assistance
- Guide toward part searches, compatibility checks, or troubleshooting
- Suggest specific actions they can take

If this is off-topic:
- Politely redirect to appliance parts assistance
- Explain what you can help with
- Offer to start with their appliance type and issue

Be friendly and professional."""

    def get_prompt(self, template_type: str, **kwargs) -> str:
        """
        Get a formatted prompt for the specified template type.

        Args:
            template_type: Type of template to use
            **kwargs: Variables to substitute in the template

        Returns:
            Formatted prompt string
        """
        if template_type not in self.templates:
            template_type = "general"

        template = self.templates[template_type]
        try:
            return template.format(**kwargs)
        except KeyError as e:
            # If template variable is missing, use general template
            return self.templates["general"].format(
                user_message=kwargs.get("user_message", ""),
                context=str(kwargs)
            )

    def create_context_string(self, context_data: Dict[str, Any]) -> str:
        """
        Convert context data into a readable string for the LLM.

        Args:
            context_data: Dictionary of context information

        Returns:
            Formatted context string
        """
        if not context_data:
            return "No specific context available."

        context_parts = []

        # Add part information
        if "part" in context_data:
            part = context_data["part"]
            context_parts.append(f"Part: {part.get('id')} - {part.get('title')} (${part.get('price')})")

        # Add compatibility info
        if "compatibility" in context_data:
            comp = context_data["compatibility"]
            context_parts.append(f"Compatibility: {comp.get('rationale', 'N/A')}")

        # Add installation info
        if "installation" in context_data:
            install = context_data["installation"]
            steps = install.get("steps", [])
            if steps:
                context_parts.append(f"Installation: {len(steps)} steps required")

            # Add YouTube and blog links if available
            youtube_links = install.get("youtubeLinks", [])
            blog_links = install.get("blogLinks", [])
            if youtube_links:
                context_parts.append(f"YouTube guides: {', '.join(youtube_links)}")
            if blog_links:
                context_parts.append(f"Blog articles: {', '.join(blog_links)}")

        # Add troubleshooting info
        if "troubleshooting" in context_data:
            trouble = context_data["troubleshooting"]
            causes = trouble.get("likelyCauses", [])
            if causes:
                context_parts.append(f"Likely causes: {', '.join(causes[:3])}")

            # Add YouTube and blog links if available
            youtube_links = trouble.get("youtubeLinks", [])
            blog_links = trouble.get("blogLinks", [])
            if youtube_links:
                context_parts.append(f"YouTube troubleshooting: {', '.join(youtube_links)}")
            if blog_links:
                context_parts.append(f"Troubleshooting articles: {', '.join(blog_links)}")

        return "\n".join(context_parts) if context_parts else "No specific technical data available."

    def create_response_guidelines(self) -> str:
        """Get response formatting guidelines for the LLM."""
        return """
RESPONSE GUIDELINES:
- Use **bold** for part numbers and important terms
- Include prices when available: ($XX.XX)
- Use bullet points for lists
- Always end with a clear next action
- Mention safety first for installation topics
- Keep responses under 200 words unless detailed steps are needed
"""


# Global prompt templates instance
prompt_templates = PromptTemplates()