"""
Logging configuration for the Binance Futures Trading Bot.

This module sets up comprehensive logging with multiple handlers:
- Rotating file handler for main logs
- Separate file handler for errors
- Colored console handler for terminal output
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional
import colorama
from colorama import Fore, Style

# Initialize colorama for cross-platform colored output
colorama.init(autoreset=True)


class ColoredFormatter(logging.Formatter):
    """
    Custom formatter that adds colors to console output based on log level.
    """
    
    # Color mapping for different log levels
    COLORS = {
        'DEBUG': Fore.CYAN,
        'INFO': Fore.BLUE,
        'WARNING': Fore.YELLOW,
        'ERROR': Fore.RED,
        'CRITICAL': Fore.RED + Style.BRIGHT,
    }
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record with appropriate color.
        
        Args:
            record: Log record to format
            
        Returns:
            Formatted and colored log string
        """
        # Get the color for this log level
        color = self.COLORS.get(record.levelname, '')
        
        # Format the message
        formatted = super().format(record)
        
        # Apply color to the entire message
        return f"{color}{formatted}{Style.RESET_ALL}"


class LoggerConfig:
    """
    Centralized logging configuration manager.
    
    Provides methods to set up and retrieve loggers with consistent
    formatting and handlers across the application.
    """
    
    # Log format string
    LOG_FORMAT = '[%(asctime)s] [%(levelname)s] [%(name)s:%(funcName)s:%(lineno)d] - %(message)s'
    DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
    
    # Log file paths
    LOG_DIR = 'logs'
    MAIN_LOG_FILE = os.path.join(LOG_DIR, 'bot.log')
    ERROR_LOG_FILE = os.path.join(LOG_DIR, 'error.log')
    
    # File handler settings
    MAX_BYTES = 10 * 1024 * 1024  # 10MB
    BACKUP_COUNT = 5
    
    _initialized = False
    _loggers = {}
    
    @classmethod
    def _ensure_log_directory(cls) -> None:
        """
        Ensure the logs directory exists.
        """
        if not os.path.exists(cls.LOG_DIR):
            os.makedirs(cls.LOG_DIR)
    
    @classmethod
    def _create_file_handler(
        cls,
        filename: str,
        level: int = logging.DEBUG
    ) -> RotatingFileHandler:
        """
        Create a rotating file handler.
        
        Args:
            filename: Path to log file
            level: Minimum log level for this handler
            
        Returns:
            Configured rotating file handler
        """
        handler = RotatingFileHandler(
            filename,
            maxBytes=cls.MAX_BYTES,
            backupCount=cls.BACKUP_COUNT,
            encoding='utf-8'
        )
        handler.setLevel(level)
        
        formatter = logging.Formatter(cls.LOG_FORMAT, cls.DATE_FORMAT)
        handler.setFormatter(formatter)
        
        return handler
    
    @classmethod
    def _create_console_handler(cls, level: int = logging.INFO) -> logging.StreamHandler:
        """
        Create a colored console handler.
        
        Args:
            level: Minimum log level for this handler
            
        Returns:
            Configured console handler with colored output
        """
        handler = logging.StreamHandler()
        handler.setLevel(level)
        
        formatter = ColoredFormatter(cls.LOG_FORMAT, cls.DATE_FORMAT)
        handler.setFormatter(formatter)
        
        return handler
    
    @classmethod
    def _create_error_handler(cls) -> RotatingFileHandler:
        """
        Create a file handler for ERROR and CRITICAL logs only.
        
        Returns:
            Configured error file handler
        """
        return cls._create_file_handler(cls.ERROR_LOG_FILE, level=logging.ERROR)
    
    @classmethod
    def setup_logger(
        cls,
        name: str,
        level: Optional[str] = None
    ) -> logging.Logger:
        """
        Configure and return a logger with file and console handlers.
        
        Args:
            name: Logger name (typically module name)
            level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            
        Returns:
            Configured logger instance
        """
        # Ensure log directory exists
        cls._ensure_log_directory()
        
        # Get or create logger
        logger = logging.getLogger(name)
        
        # Set log level
        if level:
            logger.setLevel(getattr(logging, level.upper()))
        else:
            logger.setLevel(logging.DEBUG)
        
        # Avoid adding handlers multiple times
        if not logger.handlers:
            # Main log file handler (all levels)
            main_handler = cls._create_file_handler(cls.MAIN_LOG_FILE)
            logger.addHandler(main_handler)
            
            # Error log file handler (ERROR and CRITICAL only)
            error_handler = cls._create_error_handler()
            logger.addHandler(error_handler)
            
            # Console handler (INFO and above by default)
            console_handler = cls._create_console_handler()
            logger.addHandler(console_handler)
        
        # Prevent propagation to root logger
        logger.propagate = False
        
        cls._initialized = True
        cls._loggers[name] = logger
        
        return logger
    
    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """
        Get or create a logger for a module.
        
        Args:
            name: Logger name (typically __name__ from calling module)
            
        Returns:
            Logger instance
        """
        if name in cls._loggers:
            return cls._loggers[name]
        
        return cls.setup_logger(name)
    
    @classmethod
    def set_level(cls, level: str) -> None:
        """
        Set log level for all configured loggers.
        
        Args:
            level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        log_level = getattr(logging, level.upper())
        
        for logger in cls._loggers.values():
            logger.setLevel(log_level)
    
    @classmethod
    def reset(cls) -> None:
        """
        Reset logger configuration.
        
        This method is primarily used for testing purposes.
        """
        for logger in cls._loggers.values():
            # Remove all handlers
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
        
        cls._loggers.clear()
        cls._initialized = False


# Convenience function for getting loggers
def get_logger(name: str) -> logging.Logger:
    """
    Get a configured logger instance.
    
    Args:
        name: Logger name (typically __name__ from calling module)
        
    Returns:
        Configured logger instance
        
    Example:
        >>> from logger_config import get_logger
        >>> logger = get_logger(__name__)
        >>> logger.info("Application started")
    """
    return LoggerConfig.get_logger(name)
