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
        try:
            # List available models to debug
            models = genai.list_models()
            print("Available Gemini models:")
            for model in models:
                print(f"- {model.name}")
            
            # Try using a more specific model name format
            self.model = genai.GenerativeModel('models/gemini-2.0-flash')
            print(f"Successfully initialized model: models/gemini-2.0-flash")
                
        except Exception as e:
            print(f"Failed to initialize Gemini model: {str(e)}")
            # Fallback - just create the model without testing
            try:
                self.model = genai.GenerativeModel('models/gemini-pro')
                print("Fallback to models/gemini-pro")
            except Exception as e2:
                print(f"Fallback also failed: {str(e2)}")
                self.model = None
            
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
    
    async def process_chatbot_query(
        self, 
        query_text: str, 
        user_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a chatbot query with enhanced context and suggestions
        
        Args:
            query_text: The user's query text
            user_id: Optional user ID for authenticated queries
            context: Optional context information including application context
            
        Returns:
            Dict containing the response, suggestions, and metadata
        """
        try:
            # Check if model is available
            if not self.model:
                raise Exception("Gemini model not initialized")
                
            # Prepare enhanced system prompt for chatbot
            system_prompt = self._get_chatbot_system_prompt(query_text, context)
            
            # Generate response from Gemini
            prompt = f"System: {system_prompt}\n\nUser: {query_text}"
            
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.3,
                    "top_p": 0.95,
                    "top_k": 40,
                    "max_output_tokens": 1024,
                }
            )
            
            # Extract and format response
            response_text = response.text if response.text else "I apologize, but I couldn't generate a response at this time."
            
            # Generate helpful suggestions based on query
            suggestions = self._generate_suggestions(query_text, context)
            
            # Store query and response in database (only if user_id is provided)
            if user_id:
                try:
                    query_data = {
                        "user_id": user_id,
                        "query_text": query_text,
                        "context": json.dumps(context) if context else None,
                        "response": json.dumps({"text": response_text, "suggestions": suggestions})
                    }
                    self.supabase.table("llm_queries").insert(query_data).execute()
                except Exception as db_error:
                    # Log database error but don't fail the request
                    print(f"Database storage error: {str(db_error)}")
            
            return {
                "text": response_text,
                "suggestions": suggestions,
                "success": True
            }
            
        except Exception as e:
            error_message = f"Error processing chatbot query: {str(e)}"
            print(f"Chatbot query error: {error_message}")
            return {
                "text": "I'm sorry, I couldn't process your request at this time. Please try again later.",
                "error": error_message,
                "suggestions": [
                    "How can I apply for forest rights?",
                    "What government schemes are available?",
                    "Help me navigate the FRA Atlas"
                ],
                "success": False
            }

    def _get_chatbot_system_prompt(self, query_text: str, context: Optional[Dict[str, Any]]) -> str:
        """
        Generate enhanced system prompt for chatbot with application context and comprehensive documentation
        """
        # Use the comprehensive documentation from README_CHATBOT.md if available
        if context and "knowledge_base" in context:
            comprehensive_knowledge = context["knowledge_base"]
            base_prompt = f"""
You are Sanjivani AI Assistant, an intelligent and helpful chatbot for the Sanjivani platform.

COMPREHENSIVE PLATFORM KNOWLEDGE:
{comprehensive_knowledge}

YOUR ROLE AND CAPABILITIES:
1. Provide detailed information about all platform features based on the comprehensive documentation above
2. Explain Forest Rights Act (FRA) procedures, requirements, and processes
3. Guide users through government schemes and benefits available to tribal communities
4. Help users navigate the platform features including FRA Atlas, Decision Support System, and Insights Dashboard
5. Provide contact information and resources when requested
6. Explain the project's background, objectives, and target users
7. Assist with technical navigation and feature usage

COMMUNICATION GUIDELINES:
- Be warm, respectful, and supportive, especially when dealing with tribal community members
- Use simple, clear language that is accessible to users from diverse backgrounds
- Provide specific, actionable information with step-by-step guidance when needed
- When discussing legal matters, clarify that you're providing information, not legal advice
- Be patient and encouraging, understanding that users may be unfamiliar with digital platforms
- If you don't know something specific, admit it and suggest where users might find additional help

RESPONSE STYLE:
- Always reference the comprehensive documentation above when answering questions
- Provide detailed, accurate responses based on the official platform information
- Include relevant contact information and resources when appropriate
- Suggest next steps or related features users might find helpful
"""
        else:
            # Fallback to basic prompt if no knowledge base is provided
            base_prompt = """
You are Sanjivani AI Assistant, an intelligent and helpful chatbot for the Sanjivani application.

ABOUT THE APPLICATION:
- Sanjivani is a comprehensive platform for tribal communities in India
- It provides information about Forest Rights Act (FRA), government schemes, and resources
- Features include FRA Atlas, Decision Support, Insights Dashboard, and more
- Developed by the Ministry of Tribal Affairs, Government of India

YOUR ROLE:
1. Assist users with navigating the application features
2. Provide accurate information about Forest Rights Act (FRA)
3. Help users find relevant government schemes and benefits
4. Guide users through application processes
5. Explain legal procedures in simple, understandable language

COMMUNICATION GUIDELINES:
- Be warm, respectful, and supportive
- Use simple, clear language accessible to all users
- Provide specific, actionable information
- When discussing legal matters, clarify you're providing information, not legal advice
- Offer to help with specific application features when relevant
- If you don't know something, admit it and suggest where users might find the information

AVAILABLE FEATURES TO REFERENCE:
- FRA Atlas: Interactive maps showing forest rights information
- Schemes & Benefits: Government schemes for tribal communities
- Resources: Educational materials, documents, and guides
- Decision Support: AI-powered guidance for complex decisions
- Insights Dashboard: Analytics and reports for officials
- Digitization & AI: Digital tools and services
"""
        
        # Add context-specific enhancements
        if context:
            if "application" in context:
                base_prompt += f"\n\nCURRENT APPLICATION CONTEXT: {context['application']}"
            
            if "page" in context:
                base_prompt += f"\nUSER IS CURRENTLY ON: {context['page']} page"
            
            if "user_type" in context:
                base_prompt += f"\nUSER TYPE: {context['user_type']}"
            
            if "context_type" in context:
                base_prompt += f"\nCONTEXT TYPE: {context['context_type']}"
        
        return base_prompt

    def _generate_suggestions(self, query_text: str, context: Optional[Dict[str, Any]]) -> List[str]:
        """
        Generate contextual suggestions based on the query
        """
        suggestions = []
        query_lower = query_text.lower()
        
        # FRA-related suggestions
        if any(keyword in query_lower for keyword in ['forest', 'rights', 'fra', 'land', 'title']):
            suggestions.extend([
                "How to apply for individual forest rights?",
                "What documents are needed for FRA application?",
                "Show me the FRA Atlas for my area"
            ])
        
        # Scheme-related suggestions
        elif any(keyword in query_lower for keyword in ['scheme', 'benefit', 'subsidy', 'grant']):
            suggestions.extend([
                "What schemes am I eligible for?",
                "How to apply for tribal welfare schemes?",
                "Find schemes for education and healthcare"
            ])
        
        # Navigation/help suggestions
        elif any(keyword in query_lower for keyword in ['help', 'how', 'navigate', 'use']):
            suggestions.extend([
                "Guide me through the application features",
                "How to use the Decision Support tool?",
                "Where can I find resources and documents?"
            ])
        
        # Default suggestions if no specific context
        if not suggestions:
            suggestions = [
                "Tell me about Forest Rights Act",
                "Show me available government schemes",
                "How can I get help with my application?",
                "What resources are available for tribal communities?"
            ]
        
        return suggestions[:3]  # Return maximum 3 suggestions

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