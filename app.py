import aws_cdk as cdk
from book_store.book_store_stack import BookStoreStack


app = cdk.App()
BookStoreStack(app, "BookStoreStack")

app.synth()
