Each plan step that adds an operation adds its roles here, so that steps do not edit one test file.
Use one file for each step, named `<step-id>.csv`, with the header `method,operation,roles`.
`method` is `POST` or `GET`. `roles` is the role codes with one space between them, for example `loan_officer customer_service_rep`.
The codes are the values of the constants at the top of `../test_operation_roles.py`.
Take the roles from the role matrix or from the step text.
