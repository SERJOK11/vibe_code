```plantuml
@startuml
left to right direction
skinparam packageStyle rectangle

actor "Слушатель\n(Лист)" as Student
actor "Преподаватель" as Teacher
actor "Методист" as Methodologist
actor "Администратор" as Admin
actor "Аудитор" as Auditor

rectangle "Информационная система управления ЭБ" {
    usecase "Аутентификация" as UC1
    usecase "Поиск и фильтрация\nдокументов" as UC2
    usecase "Скачивание материала" as UC3
    usecase "Запрос доступа\nк документу" as UC4
    
    usecase "Загрузка нового\nдокумента" as UC5
    usecase "Модерация материалов\n(Одобрение/Отклонение)" as UC6
    
    usecase "Управление пользователями\nи ролями" as UC7
    usecase "Настройка справочников" as UC8
    
    usecase "Просмотр журналов аудита" as UC9
    usecase "Формирование отчетов ИБ" as UC10
}

' Связи Слушателя
Student --> UC1
Student --> UC2
Student --> UC3
Student --> UC4

' Связи Преподавателя
Teacher --> UC1
Teacher --> UC2
Teacher --> UC3
Teacher --> UC5
Teacher --> UC6
Teacher --> UC4

' Связи Методиста
Methodologist --> UC1
Methodologist --> UC2
Methodologist --> UC3
Methodologist --> UC5
Methodologist --> UC6

' Связи Администратора
Admin --> UC1
Admin --> UC7
Admin --> UC8
Admin --> UC9

' Связи Аудитора (Новое!)
Auditor --> UC1
Auditor --> UC9
Auditor --> UC10



@enduml
```