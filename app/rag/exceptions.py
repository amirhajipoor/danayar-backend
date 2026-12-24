class DocumentError(Exception):
    pass


class EmptyDocumentError(DocumentError):
    pass


class UnsupportedFileTypeError(DocumentError):
    pass


class DocumentConversionError(DocumentError):
    pass


class DocumentIndexingError(DocumentError):
    pass


class DuplicateDocumentError(DocumentError):
    def __init__(self, document_id: str):
        self.document_id = document_id
        super().__init__(document_id)
