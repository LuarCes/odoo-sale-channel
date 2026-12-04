{
	'name':'Canales de venta',
	'summary':'Canales de venta con depósito y diario de facturación',
	'version':'1.0.0',
	'category':'Sales',
    'author': 'Cecilia C',
	'license':'LGPL-3',
	'depends':['sale_management','sale_stock','account'],
	'data':[
		'security/ir.model.access.csv',
		'views/sale_channel_views.xml',
        'views/sale_order_views.xml',
        'views/stock_picking_views.xml',
        'views/account_move_views.xml',
		'views/sale_credit_group_views.xml',
		'views/res_partner_views.xml',
		],
	'installable':True,
}
