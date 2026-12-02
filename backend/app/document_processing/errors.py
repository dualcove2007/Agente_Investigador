class DocumentProcessingError(Exception):
    """Error controlado al validar o procesar un PDF (se muestra al usuario)."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code
