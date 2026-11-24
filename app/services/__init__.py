"""Functions that work across several tables: search, reports, and predefined transactions.

They only read data or add changes to the database session. The routes decide when
to save, so each predefined transaction is saved with one commit (all or nothing).
"""
