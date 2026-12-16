from django.shortcuts import render
from django.template import loader
import datetime
from datetime import date, timezone
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.urls import reverse, reverse_lazy
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import redirect

from django.http import HttpResponse, JsonResponse
from .forms import ServiceRequestForm
from .models import Locations, Equipment, Nodes, Sections, Works, Staff_positions, Repair_staff, Repair_schedule, Repair_schedule_fact, Scheduled_operations, ServiceRequestPhoto


def getRepairStaff_by_user(user):
    staff = Repair_staff.objects.get(username=user)
    return staff


def format_author_name(*parts):
    return ' '.join(' '.join(part.split()) for part in parts if part and part.strip())


class MyLoginView(LoginView):
    redirect_authenticated_user = True
    
    def get_success_url(self):
        return reverse_lazy('SPR:index')
    
    def form_invalid(self, form):
        messages.error(self.request,'Неправильное имя пользователя или пароль!')
        return self.render_to_response(self.get_context_data(form=form))


@login_required
def index(request):
    staff = Repair_staff.objects.filter(username=request.user.get_username()).first()
    template = loader.get_template('SPR/index.html')
    context = {
        'user_staff': staff,
    }
    return HttpResponse(template.render(context, request))


@login_required
def service_request(request):
    staff = Repair_staff.objects.using('SPR').filter(
        username=request.user.get_username()
    ).first()
    author_display = ''
    if staff is not None:
        author_display = format_author_name(staff.name, staff.surname)
    author_display = (
        author_display
        or format_author_name(request.user.get_full_name())
        or request.user.get_username()
    )

    form = ServiceRequestForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        user=request.user,
        author_display=author_display,
    )
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic(using='SPR'):
            service_request = form.save(commit=False)
            service_request.author = author_display
            service_request.save(using='SPR')
            service_request.services.set(form.cleaned_data['services'])
            for photo in form.cleaned_data['photos']:
                ServiceRequestPhoto.objects.using('SPR').create(
                    service_request=service_request,
                    image=photo,
                )
        return redirect(f"{reverse('SPR:service_request')}?sent=1")

    template = loader.get_template('SPR/service_request_form.html')
    context = {
        'form': form,
        'submitted': request.GET.get('sent') == '1',
    }
    return HttpResponse(template.render(context, request))


@login_required
def service_request_options(request, kind, parent_id):
    if kind == 'equipment':
        options = Equipment.objects.using('SPR').filter(location_id=parent_id)
    elif kind == 'section':
        options = Sections.objects.using('SPR').filter(equipment_id=parent_id)
    elif kind == 'node':
        options = Nodes.objects.using('SPR').filter(section_id=parent_id)
    else:
        raise Http404

    return JsonResponse(list(options.order_by('name').values('id', 'name')), safe=False)


@login_required
def full_operations_page(request):
    '''Отображует страницу с полным списком оборудования и работ по каждому узлу каждой единицы оборудования'''
    staff = getRepairStaff_by_user(request.user)
    template = loader.get_template('SPR/full_operations_list_page.html')
    context={'user_staff': staff}
    return HttpResponse(template.render(context, request))


@login_required
def cur_operations_page(request):
    '''Отображует страницу со списком работ, запланированных для данного пользователя на эту неделю'''
    cur_year, cur_week, cur_day = datetime.datetime.now().isocalendar()  #return tuple(year, week, weekday)
    if cur_day != 1:
        start_cur_week_date = datetime.datetime.now() - datetime.timedelta(days = cur_day-1)  
    else:
        start_cur_week_date = datetime.datetime.now()
    finish_cur_week_date = start_cur_week_date + datetime.timedelta(days = 6)
    staff = getRepairStaff_by_user(request.user)
    template = loader.get_template('SPR/cur_operations_page.html')
    context={'user_staff': staff,
             'week': cur_week,
             'start_date': start_cur_week_date.strftime('%d.%m.%Y'),
             'finish_date': finish_cur_week_date.strftime('%d.%m.%Y')}
    return HttpResponse(template.render(context, request))


@login_required
def full_operations_list_update(request, mode):
    '''Загружает весь график ППР'''
    cur_year, cur_week, cur_day = datetime.datetime.now().isocalendar()  #return tuple(year, week, weekday)
    works = Works.objects.all()

    full_eqp_list = []
    for work in works:
        node = Nodes.objects.get(id=work.node.id)
        sect = Sections.objects.get(id=node.section.id)
        eqp = Equipment.objects.get(id=sect.equipment.id)
        loc = Locations.objects.get(id=eqp.location.id)
        staff_pos = Staff_positions.objects.get(id=work.staff_position.id)
        week_cols_plan=dict()
        week_cols_fact=dict()
        week_cols_mix=dict()
        try:
            weeks_plan = Repair_schedule.objects.get(operation=work) 
            weeks_fact = Repair_schedule_fact.objects.get(operation=work) 
            for i in range(1, 53): 
                week_plan = getattr(weeks_plan, f'_{i}')
                week_fact = getattr(weeks_fact, f'_{i}')
                if mode =='plan':
                    if  week_plan == 1:
                        week_cols_plan[f'_{i}'] = 'yellow'
                    else:
                        week_cols_plan[f'_{i}'] = 'white'
                if mode == 'mix':
                    if week_plan == 1: 
                        wp = "y"
                    else:
                        wp = "w"
                    
                    if week_fact == 0:
                        wf = "w"
                    elif week_fact == 1:
                        wf = "y"
                    elif week_fact == 2:
                        wf = "gr"
                    else:
                        wf = "r"
                    
                    week_cols_mix[f'_{i}'] = f'{wp}_{wf}'

        except: #нету графика для этой операции
            for i in range(0,52):
                week_cols_plan[f"_{i+1}"]="white"
                week_cols_fact[f"_{i+1}"]="white"
                week_cols_mix[f"_{i+1}"]="w_w"

        if mode == 'plan':
            week_cols = week_cols_plan
        elif mode == 'fact':
            week_cols = week_cols_fact
        elif mode == 'mix':
            week_cols = week_cols_mix
        full_eqp_list.append({**{"id" : work.id,
                              "loc": loc.name, 
                              "eqp": eqp.name, 
                              "sect": sect.name, 
                              "node": node.name, 
                              "staff_pos": staff_pos.name,
                              "per": work.periodicity_days,
                              "tools": work.tools,
                              "risk": work.risk,
                              "work": work.operation_content,
                              "last": work.last_service,
                              "next": work.next_service},**week_cols})

    return JsonResponse(full_eqp_list, safe=False)


@login_required
def cur_operations_list_update(request, week):
    '''Загружает задания по графику ППР для данного пользователя на текущую неделю'''
    
    cur_year, cur_week, cur_day = datetime.datetime.now().isocalendar()  #return tuple(year, week, weekday)
    delta_week = cur_week - int(week) 
    if cur_day != 1:
        start_cur_week_date = datetime.datetime.now() - datetime.timedelta(days = cur_day-1)  #текущая неделя
        start_asked_week_date = datetime.datetime.now() - datetime.timedelta(days = cur_day-1+(delta_week*7))  #неделя, которую смотрит пользователь
    else:
        start_cur_week_date = datetime.datetime.now()
        start_asked_week_date = datetime.datetime.now() - datetime.timedelta(days = delta_week*7) 
    finish_cur_week_date = start_cur_week_date + datetime.timedelta(days = 6)    
    finish_asked_week_date = start_asked_week_date + datetime.timedelta(days = 6)

    start_cur_year = Q(start_date__gte=f'{cur_year-1}-12-25')
    finish_last_week = Q(finish_date__lt=start_cur_week_date)
    expired = Q(current_status=0)
    #Запрашиваем все просроченные операии за все недели этого года, предшествующие текущей
    expired_operations=Scheduled_operations.objects.filter(start_cur_year & finish_last_week & expired) #Все пророченные работы по графику ППР, запланированные на предыдущие недели этого года
    for op in expired_operations:
        op.current_status = 3   #Если у операции стоит статус 0(ожидает выполнения), меняем статус на "просрочена"
        op.save()
        sch_fact = Repair_schedule_fact.objects.get(operation_id=op.operation.id) 
        op_year, op_week, op_day = op.start_date.isocalendar() #на какую неделю запланирована операция
        if getattr(sch_fact, f'_{op_week}') != 3:
            setattr(sch_fact, f'_{op_week}', 3) #меняем статус в фактическом графике ППР
            sch_fact.save()

    operations = Repair_schedule.objects.all()
    for operation in operations: 
        op = getattr(operation, f'_{week}')
        if op ==1 : #ищем работы, которые нужно запланировать на запрашиваемую пользователем неделю
            if len(Scheduled_operations.objects.filter(operation=operation.operation, start_date=start_asked_week_date)) == 0: #если работы ещё нет в запланированных
                sch_op = Scheduled_operations(operation=operation.operation, start_date=start_asked_week_date, finish_date=finish_asked_week_date) #создаём экземпляр в запланированных работах
                sch_op.save()
            else:
                sch_op = Scheduled_operations.objects.get(operation=operation.operation, start_date=start_asked_week_date)
                if sch_op.current_status == 1: #если выполняется
                    print(sch_op.start_timestamp)
                    print(datetime.datetime.now(timezone.utc))
                    elapsed_time = round((datetime.datetime.now(timezone.utc) - sch_op.start_timestamp ).total_seconds()/60)
                    sch_op.elapsed_time_min = elapsed_time
                    sch_op.save()

    sch_operations = Scheduled_operations.objects.filter(start_date = start_asked_week_date) #Все работы по графику ППР, запланированные на просматриваемую пользователем неделю
    full_eqp_list = []
    for op in sch_operations:
        work = op.operation
        node = Nodes.objects.get(id=work.node.id)
        sect = Sections.objects.get(id=node.section.id)
        eqp = Equipment.objects.get(id=sect.equipment.id)
        loc = Locations.objects.get(id=eqp.location.id)
        staff_pos = Staff_positions.objects.get(id=work.staff_position.id)
        try:
            staff = op.staff.name+" "+op.staff.surname
        except:
            staff = ""
        
        start_ts = datetime.datetime.strftime(op.start_timestamp+datetime.timedelta(hours=3), "%d-%m-%Y %H:%M:%S") if op.start_timestamp is not None else None
        finish_ts = datetime.datetime.strftime(op.finish_timestamp+datetime.timedelta(hours=3), "%d-%m-%Y %H:%M:%S") if op.finish_timestamp is not None else None
        full_eqp_list.append({"sch_op_id": op.id,
                              "id" : work.id,
                              "loc": loc.name, 
                              "eqp": eqp.name, 
                              "sect": sect.name, 
                              "node": node.name, 
                              "staff_pos": staff_pos.name,
                              "staff": staff,
                              "tools": work.tools,
                              "work": work.operation_content,
                              "status" : op.current_status,
                              "comment": op.comment,
                              "start_timestamp": start_ts,
                              "finish_timestamp": finish_ts})

    return JsonResponse(full_eqp_list, safe=False)


@login_required
def update_operation_status(request, sch_operation_id, week, status):
    '''Меняет статус выполнения запланированных операций'''
    staff = getRepairStaff_by_user(request.user)
    sch_op = Scheduled_operations.objects.get(id=sch_operation_id)
    if sch_op.staff==None or staff == sch_op.staff:
        if status == 'start':
            sch_op.start_timestamp = datetime.datetime.now(timezone.utc)
            sch_op.staff = staff
            sch_op.current_status = 1
        elif status == 'cancel':
            sch_op.start_timestamp = None
            sch_op.finish_timestamp = None
            sch_op.elapsed_time_min = None
            sch_op.staff = None
            sch_op.current_status = 0
        elif status == 'finish':
            sch_op.finish_timestamp = datetime.datetime.now(timezone.utc)
            elapsed_time = round((datetime.datetime.now(timezone.utc) - sch_op.start_timestamp ).total_seconds()/60)
            sch_op.elapsed_time_min = elapsed_time
            sch_op.current_status = 2
            sch_fact = Repair_schedule_fact.objects.get(operation_id=sch_op.operation.id) 
            setattr(sch_fact, f'_{week}', 2) #меняем статус в фактическом графике ППР
            sch_fact.save()
        sch_op.save()
        return HttpResponse("available")
    
    return HttpResponse(f"{sch_op.staff.name.split(' ')[0]} {sch_op.staff.surname.split(' ')[0]}")


@login_required
def add_new_repair_operation_to_bd(request):
    try:
        node = Nodes.objects.get(id=request.GET["node"])
        staff_pos = Staff_positions.objects.get(id=request.GET["staff_position"])
        new_work = Works()
        new_work.node = node
        new_work.operation_content = request.GET["op_content"]
        new_work.tools = request.GET["op_tool"]
        new_work.staff_position = staff_pos
        new_work.periodicity_days = request.GET["op_per"]
        new_work.risk = request.GET["risk"]
        new_work.save()
        return HttpResponse("saved_sucsessfuly")
    except:
        return HttpResponse("error")


@login_required
def delete_repair_operation_from_db(request, op_id):
    try:
        op = Works.objects.get(id=op_id)
        op.delete()
        return HttpResponse('deleted_sucsessfuly')
    except:
        return HttpResponse('error')


@login_required
def add_new_entity_to_bd(request):
    try:
        if request.GET["col_name"] == "loc":
            ent = Locations()
        elif request.GET["col_name"] == "eqp":
            ent = Equipment()
            loc = Locations.objects.get(id = request.GET["parent_id"])
            ent.location = loc
        elif request.GET["col_name"] == "sect":
            ent = Sections()
            eqp = Equipment.objects.get(id = request.GET["parent_id"])
            ent.equipment = eqp
        elif request.GET["col_name"] == "node":
            ent = Nodes()
            sect = Sections.objects.get(id = request.GET["parent_id"])
            ent.section = sect
        
        ent.name = request.GET["entity_name"]
        ent.save()
        return HttpResponse("saved_sucsessfuly")
    except:
        return HttpResponse("error")


@login_required
def delete_entity_from_db(request, entity_type_str, ent_id):
    try:
        if entity_type_str == 'loc':
            ent = Locations.objects.get(id=ent_id)
            ent_childs = Equipment.objects.filter(location=ent)
            if len(ent_childs) > 0:
                return HttpResponse('Ошибка! Удалите сначала всё оборудование на этом участке!')
        elif entity_type_str == 'eqp':
            ent = Equipment.objects.get(id=ent_id)
            ent_childs = Sections.objects.filter(equipment=ent)
            if len(ent_childs) > 0:
                return HttpResponse('Ошибка! Удалите сначала все разделы с этого оборудования!')
        elif entity_type_str == 'sect':
            ent = Sections.objects.get(id=ent_id)
            ent_childs = Nodes.objects.filter(section=ent)
            if len(ent_childs) > 0:
                return HttpResponse('Ошибка! Удалите сначала все узлы этого раздела!')
        elif entity_type_str == 'node':
            ent = Nodes.objects.get(id=ent_id)
            ent_childs = Works.objects.filter(node=ent)
            if len(ent_childs) > 0:
                return HttpResponse('Ошибка! Удалите сначала все операции на этом узле!')
        ent.delete()
        return HttpResponse('deleted_sucsessfuly')
    except:
        return HttpResponse('error')


@login_required
def repair_operations_editor(request, operation_id, field, data):
    '''Получает и пишет в БД изменения в графике ППР'''
    op = Works.objects.get(id=operation_id)
    if field == 'risk':
        op.risk = data
    if field == 'per':
        op.periodicity_days = data
    if field == 'tools':
        op.tools = data if data != 'None' else ''
    if field == 'work':
        op.operation_content = data
    if field[0] == '_':
        try:
            op_ = Repair_schedule.objects.get(operation=op)
        except:
            op_ = Repair_schedule(operation=op)

        try: #проверяем, что существует фактический график
            op_fact = Repair_schedule_fact.objects.get(operation=op)
        except:
            op_fact = Repair_schedule_fact(operation=op)
            
        if data == 'white':
            exec(f'op_.{field} = 0')
            exec(f'op_fact.{field} = 0')
        elif data == 'yellow':
            exec(f'op_.{field} = 1')
            exec(f'op_fact.{field} = 1')
        op_.save()
        op_fact.save()
    op.save()
    return HttpResponse(request)


@login_required
def sch_repair_operations_editor(request, operation_id, field, data):
    '''Получает и пишет в БД изменения в выполняемых операциях'''
    op = Scheduled_operations.objects.get(id=operation_id)
    if field == 'comment':
        op.comment = data
        
    op.save()
    return HttpResponse(request)


@login_required
def week_report_page(request):
    '''Отображает страницу отчёта за предыдущую неделю'''
    template = loader.get_template('SPR/week_report_page.html')
    staff = getRepairStaff_by_user(request.user)

    cur_year, cur_week, cur_day = datetime.datetime.now().isocalendar()  #return tuple(year, week, weekday)
    start_last_week_date = datetime.datetime.now() - datetime.timedelta(days = cur_day-1+7)  
    finish_last_week_date = start_last_week_date + datetime.timedelta(days = 6)

    def calculation_elapsed_time(op_completed):
        staff_dict = dict()
        elapsed_time = 0
        for op in op_completed: #сортируем операции в словарь по сотрудникам, выполнявшим операции
            if op.staff not in staff_dict:
                staff_dict[op.staff] = [op, ]
            else:
                staff_dict[op.staff].append(op)
        for k, user_op_completed in staff_dict.items():
            elapsed_time_dict = dict()
            for op in user_op_completed: #сортируем операции в словарь. Операции с одновременным началом попадают в список под один ключ словаря
                new_key = True
                for op_in_dict in elapsed_time_dict.keys():
                    if abs(op_in_dict - op.start_timestamp) < datetime.timedelta(minutes = 2): #если среди операций уже есть операция с таким же временем начала
                        elapsed_time_dict[op_in_dict].append(op)#добавляем операции с одновременным началом под один ключ
                        new_key=False
                        break
                if new_key:
                    elapsed_time_dict[op.start_timestamp]=[op,]
            for k, ops in elapsed_time_dict.items():
                elapsed_time += max([op.elapsed_time_min for op in ops]) 

        return elapsed_time

    operations = Scheduled_operations.objects.filter(start_date=start_last_week_date)
    op_scheduled = operations
    op_completed = [op for op in operations if op.current_status==2]
    elapsed_time = calculation_elapsed_time(op_completed) #sum([op.elapsed_time_min for op in op_completed])
    num_of_staff = len(set([op.staff for op in op_completed]))

    context={'user_staff': staff,
             'week': cur_week-1,
             'start_date':  start_last_week_date.strftime('%d.%m.%Y'),
             'finish_date': finish_last_week_date.strftime('%d.%m.%Y'),
             'op_scheduled': len(op_scheduled),
             'op_completed': len(op_completed),
             'elapsed_time': f'{elapsed_time//60} ч. {elapsed_time%60} мин.',
             'elapsed_time_avg': f'{round(elapsed_time/num_of_staff)//60} ч. {round(elapsed_time/num_of_staff)%60} мин.' if num_of_staff!=0 else '0 мин.',
             'num_of_staff': num_of_staff
            }
    return HttpResponse(template.render(context, request))


@login_required
def uncompleted_list_update(request, week):
    cur_year, cur_week, cur_day = datetime.datetime.now().isocalendar()  #return tuple(year, week, weekday)
    delta_week = cur_week - int(week)
    start_week_date = datetime.datetime.now() - datetime.timedelta(days = cur_day-1+(7*delta_week)) 

    def calculation_elapsed_time(op_completed):
        staff_dict = dict()
        elapsed_time = 0
        for op in op_completed: #сортируем операции в словарь по сотрудникам, выполнявшим операции
            if op.staff not in staff_dict:
                staff_dict[op.staff] = [op, ]
            else:
                staff_dict[op.staff].append(op)
        for k, user_op_completed in staff_dict.items():
            elapsed_time_dict = dict()
            for op in user_op_completed: #сортируем операции в словарь. Операции с одновременным началом попадают в список под один ключ словаря
                new_key = True
                for op_in_dict in elapsed_time_dict.keys():
                    if abs(op_in_dict - op.start_timestamp) < datetime.timedelta(minutes = 2): #если среди операций уже есть операция с таким же временем начала
                        elapsed_time_dict[op_in_dict].append(op)#добавляем операции с одновременным началом под один ключ
                        new_key=False
                        break
                if new_key:
                    elapsed_time_dict[op.start_timestamp]=[op,]
            for k, ops in elapsed_time_dict.items():
                elapsed_time += max([op.elapsed_time_min for op in ops]) 

        return elapsed_time
         
    operations = Scheduled_operations.objects.filter(start_date=start_week_date)
    op_scheduled = operations
    op_completed = [op for op in operations if op.current_status==2] #выполненные
    elapsed_time = calculation_elapsed_time(op_completed) #sum([op.elapsed_time_min for op in op_completed])  
    num_of_staff = len(set([op.staff for op in op_completed]))
    context={'op_scheduled': len(op_scheduled),
             'op_completed': len(op_completed),
             'elapsed_time': f'{elapsed_time//60} ч. {elapsed_time%60} мин.',
             'elapsed_time_avg': f'{round(elapsed_time/num_of_staff)//60} ч. {round(elapsed_time/num_of_staff)%60} мин.' if num_of_staff!=0 else '0 мин.',
             'num_of_staff': num_of_staff
            }
    ops = [op for op in operations if op.current_status!=2] #просроченные
    ops_list=[]
    for op in ops:
        try:
            staff = op.staff.name+" "+op.staff.surname
        except:
            staff = ""
        work = op.operation
        node = Nodes.objects.get(id=work.node.id)
        sect = Sections.objects.get(id=node.section.id)
        eqp = Equipment.objects.get(id=sect.equipment.id)
        loc = Locations.objects.get(id=eqp.location.id)
        start_ts = datetime.datetime.strftime(op.start_timestamp+datetime.timedelta(hours=3), "%d-%m-%Y %H:%M:%S") if op.start_timestamp is not None else None
        ops_list.append({"sch_op_id": op.id,
                        "id" : work.id,
                        "loc": loc.name, 
                        "eqp": eqp.name, 
                        "sect": sect.name, 
                        "node": node.name, 
                        "work": work.operation_content,
                        "staff": staff,
                        "status" : op.current_status,
                        "start_timestamp": start_ts,
                        "comment": op.comment,
                        })

    return JsonResponse([ops_list, context], safe=False)


@login_required
def equipment_journal_page(request):
    template = loader.get_template('SPR/equipment_journal_page.html')
    return equipment_page(request,template)

@login_required
def equipment_service_page(request):
    template = loader.get_template('SPR/equipment_service_page.html')
    return equipment_page(request,template)


@login_required
def equipment_page(request, template):
    locs_list = Locations.objects.all()
    locs_list = [(loc.id, loc.name) for loc in locs_list]
      
    if "location" in request.GET and request.GET["location"]!="":
        eqps_list = Equipment.objects.filter(location=request.GET["location"]) 
        eqps_list = [(eqp.id, eqp.name) for eqp in eqps_list]  
        context = {'eqps_list': eqps_list,}
        template = loader.get_template('SPR/equipment_form.html')      
        return HttpResponse(template.render(context, request))     
    elif "location" in request.GET and request.GET["location"]=="": #когда участок не выбрали, нужно вернуть список всех участков
        context = {'locs_list': locs_list,}
        return HttpResponse()
    if "equipment" in request.GET: 
        sects_list = Sections.objects.filter(equipment=request.GET["equipment"])           
        sects_list = [(sect.id, sect.name) for sect in sects_list]
        context = {'sects_list': sects_list,}
        template = loader.get_template('SPR/section_form.html') 
        return HttpResponse(template.render(context, request))
    if "section" in request.GET:
        nodes_list = Nodes.objects.filter(section=request.GET["section"])   
        nodes_list = [(node.id, node.name) for node in nodes_list] 
        context = {'nodes_list': nodes_list,}
        template = loader.get_template('SPR/node_form.html') 
        return HttpResponse(template.render(context, request))    
    if "new_operation" in request.GET:
        user_position = Repair_staff.objects.filter(username=request.user)[0].position #должность пользователя(объект Staff_positions)
        user_service = user_position.service.id #служба пользователя(id)
        service_positions = Staff_positions.objects.filter(service=user_service) #должности, входящие в эту службу
        serv_pos_list = [(pos.id, pos.name) for pos in service_positions]
        print(serv_pos_list)
        context = {'staff_pos_list': serv_pos_list,}
        template = loader.get_template('SPR/new_operation_form.html') 
        return HttpResponse(template.render(context, request)) 
    if "new_entity" in request.GET:
        template = loader.get_template('SPR/new_entity_form.html') 
        context = {
            'col_name': request.GET['col_name'], 
            'new_str_name': request.GET['new_str_name']
        }
        return HttpResponse(template.render(context, request)) 
    else:
        context={'locs_list': locs_list,}

    return HttpResponse(template.render(context, request))


@login_required
def last_operations_list(request, loc, eqp, sect, node):
    op_list = []
    works_list=[]

    if node not in ("0", "-1"):
        works_list = Works.objects.filter(node=int(node))
    else:
        if sect not in ("0", "-1"):
            nodes = Nodes.objects.filter(section=int(sect))
            works_list = Works.objects.filter(node__in=nodes)
        else:
            if eqp not in ("0", "-1"):
                sections = Sections.objects.filter(equipment=int(eqp))
                nodes = Nodes.objects.filter(section__in=sections)
                works_list = Works.objects.filter(node__in=nodes)
            else:
                if loc not in ("0", "-1"):
                    equipments = Equipment.objects.filter(location = int(loc))
                    sections = Sections.objects.filter(equipment__in=equipments)
                    nodes = Nodes.objects.filter(section__in=sections)
                    works_list = Works.objects.filter(node__in=nodes)


    if len(works_list) > 0:
        works = Q(operation__in=works_list)
        completed = Q(current_status=2)
        op_list = Scheduled_operations.objects.filter(works & completed)

    operations_list = []
    for op in op_list:
        work = op.operation
        node = Nodes.objects.get(id=work.node.id)
        sect = Sections.objects.get(id=node.section.id)
        eqp = Equipment.objects.get(id=sect.equipment.id)
        loc = Locations.objects.get(id=eqp.location.id)
        staff_pos = Staff_positions.objects.get(id=work.staff_position.id)
        try:
            staff = op.staff.name.split(' ')[0]+" "+op.staff.surname.split(' ')[0]
        except:
            staff = ""
        
        start_ts = datetime.datetime.strftime(op.start_timestamp+datetime.timedelta(hours=3), "%d-%m-%Y %H:%M:%S") if op.start_timestamp is not None else None
        finish_ts = datetime.datetime.strftime(op.finish_timestamp+datetime.timedelta(hours=3), "%d-%m-%Y %H:%M:%S") if op.finish_timestamp is not None else None
        operations_list.append({"sch_op_id": op.id,
                        "id" : work.id,
                        "loc": loc.name, 
                        "eqp": eqp.name, 
                        "sect": sect.name, 
                        "node": node.name, 
                        "staff_pos": staff_pos.name,
                        "staff": staff,
                        "tools": work.tools,
                        "work": work.operation_content,
                        "status" : op.current_status,
                        "comment": op.comment,
                        "start_timestamp": start_ts,
                        "finish_timestamp": finish_ts,
                        "elapsed_time":op.elapsed_time_min})    

    return JsonResponse(operations_list, safe=False)


@login_required
def update_equipment_tree(request, loc, eqp, sect, node):
    composition = []
    if node not in ("0", "-1"):
        works_list = Works.objects.filter(node=int(node))
        if len(works_list) == 0:
            composition.append({"work_content": ""}) 
        for work in works_list:
            staff_pos = Staff_positions.objects.get(id=work.staff_position.id)
            week_cols_plan=dict()
            week_cols_fact=dict()
            try:
                weeks_plan = Repair_schedule.objects.get(operation=work) 
                weeks_fact = Repair_schedule_fact.objects.get(operation=work) 
                for i in range(1, 53): 
                    week_plan = getattr(weeks_plan, f'_{i}')
                    week_fact = getattr(weeks_fact, f'_{i}')
                    if  week_plan == 1:
                        week_cols_plan[f'_{i}'] = 'yellow'
                    else:
                        week_cols_plan[f'_{i}'] = 'white'
                    
                    if week_fact == 0:
                        week_cols_fact[f'__{i}'] = "white"
                    elif week_fact == 1:
                        week_cols_fact[f'__{i}'] = "yellow"
                    elif week_fact == 2:
                        week_cols_fact[f'__{i}'] = "green"
                    else:
                        week_cols_fact[f'__{i}'] = "red"

            except: #нету графика для этой операции
                for i in range(0,52):
                    week_cols_plan[f"_{i+1}"]="white"
                    week_cols_fact[f"__{i+1}"]="white"

            composition.append({**{"id": work.id,
            "work_content": work.operation_content,
            "tools": work.tools,
            "staff_pos": staff_pos.name,
            "per_days": work.periodicity_days,
            "risk": work.risk,
            }, **week_cols_plan, **week_cols_fact})
        staff = getRepairStaff_by_user(request.user)
        user_position = staff.position
        user_service = user_position.service.id #служба пользователя(id)
        service_positions = Staff_positions.objects.filter(service=user_service) #должности, входящие в эту службу
        service_works = Works.objects.filter(staff_position__in = service_positions) #операции, которые выполняет эта служба
        week_cols_sum = dict()
        for i in range(1, 53):
            week_cols_sum[f'_{i}']=0
        schedues = Repair_schedule.objects.filter(operation__in=service_works) 
        for work_sch in schedues: #считаем количество операций на каждой неделе
            for i in range(1, 53):
                try: 
                    week_plan = getattr(work_sch, f'_{i}')
                    if week_plan==1:
                        week_cols_sum[f'_{i}']+=1
                except:
                    pass
        composition.append({**{"work_content": "Общее количество операций"}, **week_cols_sum})
    else:
        if sect not in ("0", "-1"):
            nodes = Nodes.objects.filter(section=int(sect))
            if len(nodes) == 0:
                        composition.append({"node_name": ""}) 
            for node in nodes:
                composition.append({"node_name": node.name, "id": node.id})
        else:
            if eqp not in ("0", "-1"):
                sections = Sections.objects.filter(equipment=int(eqp))
                if len(sections) == 0:
                        composition.append({"sect_name": ""}) 
                for sect in sections:
                    composition.append({"sect_name": sect.name, "id": sect.id})
            else:
                if loc not in ("0", "-1"):
                    equipments = Equipment.objects.filter(location = int(loc))
                    if len(equipments) == 0:
                        composition.append({"eqp_name": ""}) 
                    for eqp in equipments:
                        composition.append({"eqp_name": eqp.name, "id": eqp.id}) 
                elif loc=="0":
                    locals = Locations.objects.all()
                    if len(locals) == 0:
                        composition.append({"loc_name": ""}) 
                    for loc in locals:
                        composition.append({"loc_name": loc.name, "id": loc.id}) 

    return JsonResponse(composition, safe=False)