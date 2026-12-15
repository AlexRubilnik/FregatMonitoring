class SPRRouter:
    """Роутер для определения, какой БД пользоваться приложению, и в каких случаях"""

    def db_for_read(self, model, **hints):
        if model._meta.db_table in ('Equipment','Locations','Sections','Nodes', 'Repair_operations', 'Repair_staff', 'Repair_schedule', 'Fact_repair_schedule', 'Staff_positions', 'Services', 'Scheduled_operations', 'Service_requests', 'Service_request_services', 'Service_request_photos'):
            return 'SPR'

    def db_for_write(self, model, **hints):
        if model._meta.db_table in ('Equipment','Locations','Sections','Nodes', 'Repair_operations', 'Repair_staff', 'Repair_schedule', 'Fact_repair_schedule', 'Staff_positions', 'Services', 'Scheduled_operations', 'Service_requests', 'Service_request_services', 'Service_request_photos'):
            return 'SPR'

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label == 'SPR':
            return db == 'SPR'
