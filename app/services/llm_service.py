from typing import Dict, Any, Optional, List
import json
import google.generativeai as genai
from app.core.config import settings
from app.db.database import get_supabase_client

# Configure the Gemini API
genai.configure(api_key=settings.GEMINI_API_KEY)

class LLMService:
    def __init__(self):
        """Initialize the LLM service with Gemini configuration"""
        self.model = genai.GenerativeModel('gemini-1.5-pro')
        self.supabase = get_supabase_client()
    
    async def process_query(
        self, 
        query_text: str, 
        user_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a query using Gemini API and store in database
        
        Args:
            query_text: The user's query text
            user_id: Optional user ID for authenticated queries
            context: Optional context information
            
        Returns:
            Dict containing the response and metadata
        """
        try:
            # Prepare system prompt based on query type
            system_prompt = self._get_system_prompt(query_text, context)
            
            # Generate response from Gemini
            response = self.model.generate_content(
                [
                    {"role": "system", "parts": [system_prompt]},
                    {"role": "user", "parts": [query_text]}
                ],
                generation_config={
                    "temperature": 0.2,
                    "top_p": 0.95,
                    "top_k": 40,
                    "max_output_tokens": 2048,
                }
            )
            
            # Extract and format response
            response_text = response.text
            
            # Store query and response in database
            query_data = {
                "user_id": user_id,
                "query_text": query_text,
                "context": json.dumps(context) if context else None,
                "response": json.dumps({"text": response_text})
            }
            
            # Insert into Supabase
            if user_id:
                self.supabase.table("llm_queries").insert(query_data).execute()
            
            return {
                "text": response_text,
                "success": True
            }
            
        except Exception as e:
            error_message = f"Error processing query: {str(e)}"
            return {
                "text": "I'm sorry, I couldn't process your request at this time. Please try again later.",
                "error": error_message,
                "success": False
            }
    
    def _get_system_prompt(self, query_text: str, context: Optional[Dict[str, Any]]) -> str:
        """
        Generate appropriate system prompt based on query context
        """
        base_prompt = """
        You are Sanjivani AI, a helpful assistant for tribal communities in India.
        Your purpose is to provide accurate, helpful information about Forest Rights Act (FRA),
        government schemes, benefits, and resources available to tribal communities.
        
        Please follow these guidelines:
        1. Be respectful, clear, and concise in your responses
        2. Provide factual information about FRA, schemes, and tribal rights
        3. When discussing legal matters, clarify you're not providing legal advice
        4. Suggest relevant government schemes when appropriate
        5. Use simple language that's easy to understand
        6. If you don't know something, admit it rather than making up information
        """
        
        # Add context-specific instructions if available
        if context:
            if context.get("type") == "fra_help":
                base_prompt += """
                The user is asking about Forest Rights Act (FRA). Focus on:
                - Explaining FRA provisions in simple terms
                - Application process for individual and community forest rights
                - Required documents and procedures
                - Common challenges and solutions
                """
            elif context.get("type") == "scheme_help":
                base_prompt += """
                The user is asking about government schemes. Focus on:
                - Eligibility criteria for relevant schemes
                - Application procedures and deadlines
                - Required documents
                - Benefits provided by the schemes
                """
        
        return base_prompt
    
    async def get_recommendations(
        self, 
        user_id: str, 
        recommendation_type: str
    ) -> List[Dict[str, Any]]:
        """
        Get personalized recommendations for a user
        
        Args:
            user_id: The user's ID
            recommendation_type: Type of recommendation ('schemes' or 'resources')
            
        Returns:
            List of recommended items
        """
        try:
            if recommendation_type == "schemes":
                # Call the Supabase function for scheme recommendations
                response = self.supabase.rpc(
                    "get_recommended_schemes", 
                    {"user_id_param": user_id}
                ).execute()
                return response.data
                
            elif recommendation_type == "resources":
                # Call the Supabase function for resource recommendations
                response = self.supabase.rpc(
                    "get_recommended_resources", 
                    {"user_id_param": user_id}
                ).execute()
                return response.data
                
            else:
                return []
                
        except Exception as e:
            print(f"Error getting recommendations: {str(e)}")
            return []