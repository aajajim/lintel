# Business rules

Cited in the spec as `BR-n`.

## Orders

### BR-1

An order is for at least one day. The first and the last day both count.

### BR-2

An order can start tomorrow at the earliest if it is made before 14:00, the day after otherwise.

### BR-3

The depot nearest to the site serves it; another depot is asked when it has none of the model.

### BR-4

A machine is assigned the evening before delivery, not earlier, except for the models marked `scarce`, which are reserved with the order.

### BR-5

An order changes free of charge until the evening before its first day.

### BR-6

A company whose oldest unpaid invoice is more than 45 days late makes no new order.

### BR-7

Buyers order for any site; a site manager orders for the sites they are named for.

### BR-8

The first order of a company waits until accounting has agreed a credit limit, which takes up to one working day.

## Prices

### BR-9

The day rate depends on the model and on the length: up to 5 days, 6 to 20, more than 20.

### BR-10

Saturdays count half, Sundays and public holidays nothing, unless the machine is used; the hour counter tells.

### BR-11

A discount belongs to the contract of a company and applies to rates, not to transport or damage.

### BR-12

The rates agreed with an order hold until its machines are back, for every day they are out, however long that becomes.

### BR-13

Transport is charged per trip, by distance band.

### BR-14

Fuel is charged at the price of the day of return.

### BR-15

Prices exclude VAT; the rate is that of the day of the service.

## Transport

### BR-16

A delivery has a window of two hours, agreed the day before.

### BR-17

Nobody at the site: the driver waits 20 minutes, then brings the machine back; the trip is charged.

### BR-18

A machine above 3.5 tonnes needs a driver with the heavy licence and a site marked as reachable by truck.

### BR-19

Collection takes place within two working days after off-hire; the rental ends on the day of off-hire all the same.

## Fleet

### BR-20

A machine whose inspection expires is withdrawn before that day; it may not be on a site on or after it.

### BR-21

Every machine that comes back is looked at by the workshop before it goes out again, whatever its user says.

### BR-22

Damage beyond wear is charged at cost after an estimate the company has seen.

### BR-23

A machine with more than 500 hours since its last service goes to the workshop at its next return.

### BR-24

How many machines a depot has or has free is not told outside; to a customer a model is available on a day, or it is not.

## People

### BR-25

A company's administrator adds and removes its users and gives them their role.

### BR-26

Prices, rates and invoices are for the roles `buyer` and `accounts`. Site managers work with machines and days, and are not shown amounts: many are subcontractors.

### BR-27

We telephone nobody and send no message to a telephone between 20:00 and 07:00 at the site; what is due then waits until 07:00.

### BR-28

A user who has not signed in for 12 months is blocked.

## Money

### BR-29

Invoices go out on the last working day of the month, one per site.

### BR-30

An invoice is due 30 days after its date.

### BR-31

A complaint about an invoice stops its reminders until it is settled.

### BR-32

Reminders are sent 5, 20 and 40 days after the due day.

## Documents

### BR-33

Delivery notes, with the name and the signature on them, and inspection reports are kept 10 years. The law on machines leaves no exception.

### BR-34

Photos of damage are kept until the claim is settled, then one year.
