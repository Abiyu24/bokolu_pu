{
    'name': 'Custom purchase Request Intial',
    'version': '1.0',
    'summary': 'Module to handle custom requests with product details',
    'description': 'A module to manage requests with inline product details.',
    'author': 'Your Name',
    'depends': ['base', 'product', 'contacts','purchase','account','stock'],
    'data': [
        
        'security/groups.xml',
        'security/ir.model.access.csv',
        
        'data/sequence_data.xml',
        'data/market_analysis_sequence.xml',
         'data/purchase_order_sequence.xml',
        'data/market_analysis_payment_request_sequence.xml',
        'data/custom_purchase_request_market_analysis_sequence.xml',
         'views/purchase_request_intial_view.xml',
        'views/market_analysis_view.xml',
        'views/purchase_request_view.xml',
        'views/market_analysis_payment_request_view.xml',
        'views/account_payment_market_analysis_view.xml',
        'views/amount_threshold_required_ceo.xml',
        'views/exchange_rate_view.xml',
        'wizard/purchase_request_type_views.xml',
        'report/market_analysis_report.xml',
        
        
       
        
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}

