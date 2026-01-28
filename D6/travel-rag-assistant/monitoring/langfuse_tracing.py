"""
LangFuse integration for observability and tracing
"""
from langfuse import Langfuse
from langfuse.decorators import langfuse_context, observe
try:
    from langfuse.callback import CallbackHandler
except ImportError:
    try:
        from langchain_community.callbacks.langfuse import LangfuseCallbackHandler as CallbackHandler
    except ImportError:
        CallbackHandler = None

from config import get_settings
from typing import Optional
import time

class LangFuseTracer:
    """LangFuse tracing manager"""
    
    def __init__(self):
        """Initialize LangFuse client"""
        settings = get_settings()
        
        try:
            self.langfuse = Langfuse(
                secret_key=settings.LANGFUSE_SECRET_KEY,
                public_key=settings.LANGFUSE_PUBLIC_KEY,
                host=settings.LANGFUSE_HOST
            )
            self.secret_key = settings.LANGFUSE_SECRET_KEY
            self.public_key = settings.LANGFUSE_PUBLIC_KEY
            self.host = settings.LANGFUSE_HOST
            self.enabled = True
            
            # Test connection
            print(f"🔗 LangFuse connected to: {self.host}")
        except Exception as e:
            print(f"⚠️  LangFuse initialization failed: {e}")
            print("⚠️  Continuing without LangFuse tracing...")
            self.enabled = False
            self.langfuse = None
            self.secret_key = None
            self.public_key = None
            self.host = None
        
        self.callback_handler = None
        self.last_trace_id = None
        
        if self.enabled:
            print("✅ LangFuse tracer initialized")
        else:
            print("⚠️  LangFuse tracer disabled")
    
    def get_callback_handler(self, user_id: Optional[str] = None, 
                            session_id: Optional[str] = None):
        """
        Get LangChain callback handler
        
        Args:
            user_id: Optional user identifier
            session_id: Optional session identifier
            
        Returns:
            CallbackHandler instance or None
        """
        if not self.enabled or CallbackHandler is None:
            print("⚠️  Callback handler disabled")
            return None
            
        try:
            self.callback_handler = CallbackHandler(
                secret_key=self.secret_key,
                public_key=self.public_key,
                host=self.host,
                user_id=user_id,
                session_id=session_id
            )
            print(f"✅ Created callback handler (session: {session_id or 'default'})")
            return self.callback_handler
        except Exception as e:
            print(f"⚠️  Failed to create callback handler: {e}")
            return None
    
    def get_trace_url(self) -> Optional[str]:
        """
        Get URL of the last trace
        
        Returns:
            Trace URL or None
        """
        if not self.enabled or not self.callback_handler:
            return None
            
        try:
            if hasattr(self.callback_handler, 'trace'):
                trace = self.callback_handler.trace
                if trace and hasattr(trace, 'id'):
                    url = f"{self.host}/trace/{trace.id}"
                    print(f"🔗 Trace URL: {url}")
                    return url
        except Exception as e:
            print(f"⚠️  Error getting trace URL: {e}")
        return None
    
    def get_trace_id(self) -> str:
        """
        Get ID of the last trace
        
        Returns:
            Trace ID or placeholder
        """
        if not self.enabled or not self.callback_handler:
            return "tracing-disabled"
            
        try:
            # Wait a moment for trace to be created
            time.sleep(0.1)
            
            if hasattr(self.callback_handler, 'trace'):
                trace = self.callback_handler.trace
                if trace and hasattr(trace, 'id'):
                    self.last_trace_id = trace.id
                    print(f"📊 Trace ID: {trace.id}")
                    return trace.id
                else:
                    print("⚠️  Trace object exists but no ID found")
            else:
                print("⚠️  No trace attribute on callback handler")
        except Exception as e:
            print(f"⚠️  Error getting trace ID: {e}")
            
        return self.last_trace_id or "no-trace-id"
    
    def flush(self):
        """Flush pending traces to LangFuse"""
        if self.enabled and self.langfuse:
            try:
                # Get trace info before flushing
                trace_url = self.get_trace_url()
                
                self.langfuse.flush()
                print(f"📤 Flushed to LangFuse successfully")
                
                if trace_url:
                    print(f"🔍 View trace: {trace_url}")
                    
            except Exception as e:
                print(f"⚠️  Error flushing to LangFuse: {e}")


# Singleton instance
_langfuse_tracer = None

def get_langfuse_tracer() -> LangFuseTracer:
    """Get or create singleton LangFuse tracer"""
    global _langfuse_tracer
    if _langfuse_tracer is None:
        _langfuse_tracer = LangFuseTracer()
    return _langfuse_tracer
