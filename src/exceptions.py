"""
Custom exception classes for the Binance Futures Trading Bot.

This module defines a hierarchy of exceptions for clear error categorization
and handling throughout the application.
"""

from typing import Optional


class BotException(Exception):
    """Base exception for all bot-related errors."""
    
    def __init__(self, message: str):
        """
        Initialize the base exception.
        
        Args:
            message: Error message describing the exception
        """
        self.message = message
        super().__init__(self.message)


class ConfigurationError(BotException):
    """Exception raised for configuration-related errors."""
    
    def __init__(self, message: str, missing_vars: Optional[list] = None):
        """
        Initialize configuration error.
        
        Args:
            message: Error message
            missing_vars: List of missing configuration variables
        """
        self.missing_vars = missing_vars or []
        super().__init__(message)


class ValidationError(BotException):
    """Exception raised for input validation errors."""
    
    def __init__(self, message: str, parameter: Optional[str] = None):
        """
        Initialize validation error.
        
        Args:
            message: Error message
            parameter: Name of the parameter that failed validation
        """
        self.parameter = parameter
        super().__init__(message)


class InsufficientBalanceError(BotException):
    """Exception raised when account balance is insufficient."""
    
    def __init__(self, message: str, required: float, available: float):
        """
        Initialize insufficient balance error.
        
        Args:
            message: Error message
            required: Required balance amount
            available: Available balance amount
        """
        self.required = required
        self.available = available
        super().__init__(message)


class OrderExecutionError(BotException):
    """Exception raised for order execution failures."""
    
    def __init__(self, message: str, order_details: Optional[dict] = None):
        """
        Initialize order execution error.
        
        Args:
            message: Error message
            order_details: Dictionary containing order details
        """
        self.order_details = order_details or {}
        super().__init__(message)


class APIError(BotException):
    """Exception raised for Binance API errors."""
    
    def __init__(self, message: str, code: Optional[int] = None):
        """
        Initialize API error.
        
        Args:
            message: Error message from API
            code: API error code
        """
        self.code = code
        super().__init__(message)
